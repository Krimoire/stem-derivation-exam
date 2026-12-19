#!/usr/bin/env python3
"""Choose uncovered task slots from a finite-material coverage inventory."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load(path: str) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("input must be a JSON object")
    return value


def plan(inventory: dict[str, Any], pack: dict[str, Any] | None = None, review=None, *, allow_extensions=False) -> dict[str, Any]:
    """Use provisional coverage unless explicit review data is provided."""
    from verify_pack import COVERAGE_KEYS, normalize_candidates, _material_values, validate, check_scope
    if pack is not None:
        check_scope(pack, allow_extensions)
    covered = {key: set() for key in COVERAGE_KEYS}
    rows = normalize_candidates(pack or {})
    if review is not None:
        ids = {row['task_id'] for row in rows}
        if len(ids) != len(rows) or not review.keys() <= ids:
            raise ValueError('ambiguous or unknown review task IDs')
        for verdict in review.values():
            if not isinstance(verdict, dict):
                raise ValueError('review verdict must be an object')
            for axis in ('content_decision', 'metadata_decision', 'decision'):
                if axis in verdict and verdict[axis] not in ('pass','revise','reject'):
                    raise ValueError(f'invalid {axis}')
            if 'decision' not in verdict:
                raise ValueError('missing review decision')
            if verdict['decision'] == 'pass' and any(verdict.get(k, 'pass') != 'pass' for k in ('content_decision', 'metadata_decision')):
                raise ValueError('overall pass conflicts with review dimensions')
    # A rejected row may itself be malformed. Never credit an invalid accepted row.
    if pack is not None:
        checked = pack
        if review is not None:
            accepted = [row for row in rows if review.get(row['task_id'], {}).get('decision') == 'pass']
            checked = {**pack, 'candidates': accepted, 'gaps': ['partial review']}
        if review is None or checked['candidates']:
            errors, _, _ = validate(checked, allow_extensions=allow_extensions)
            if errors:
                raise ValueError('; '.join(errors))
    for row in rows:
        delta = row['coverage_delta']
        if review is not None:
            verdict = review.get(row['task_id'])
            if not verdict or verdict['decision'] != 'pass':
                continue
            delta = verdict.get('accepted_delta', {})
            if not isinstance(delta, dict) or 'judgments' not in delta:
                raise ValueError('review accepted_delta must explicitly include judgments')
        declared = row['coverage_delta']
        for key, values in delta.items():
            if key not in covered or not isinstance(values, list) or not all(isinstance(x, str) for x in values):
                raise ValueError(f'invalid dimension: {key}')
            if not set(values).issubset(declared.get(key, [])):
                raise ValueError('review may only credit declared coverage')
            covered[key].update(_material_values(row, key, values))

    missing = {}
    for key in COVERAGE_KEYS:
        targets = inventory.get(key, [])
        if key == 'judgments' and not targets and pack:
            targets = [{'id': k, 'label': v} for k, v in pack['inventory'].items()]
        remaining = []
        for target in targets:
            if isinstance(target, str):
                target = {'id': target}
            if target['id'] not in covered[key]:
                remaining.append(target)
        missing[key] = sorted(remaining, key=lambda item: (-item.get('priority', 1), item['id']))

    suggestions = []
    if review is not None:
        for row in rows:
            verdict = review.get(row['task_id'], {})
            needed = [j for j in row['coverage_delta']['judgments'] if j not in covered['judgments']]
            if needed and verdict.get('decision') in ('revise', 'reject'):
                suggestions.append({
                    'task_type': row.get('task_type', 'derive'),
                    'priority': 2,
                    'repair_task_id': row['task_id'],
                    'repair_scope': verdict.get('repair_scope', []),
                    'reason': verdict.get('reason', f"{verdict['decision']} requires a replacement candidate"),
                    'requires': {'judgments': needed},
                })
    for slot in inventory.get('task_slots', []):
        requirements = slot.get('requires', {'operations': [slot.get('operation', slot['task_type'])]})
        if any(set(values) - covered[key] for key, values in requirements.items()):
            suggestions.append(slot)
    suggestions.sort(key=lambda item: (-item.get('priority', 1), item['task_type']))
    return {'mode': 'reviewed' if review is not None else 'provisional', 'missing': missing,
            'suggested_task_slots': suggestions, 'covered': {k: sorted(v) for k, v in covered.items()},
            'notes': inventory.get('notes', [])}


DEFAULT_TARGETS = {'core_coverage': 0.90, 'variation': 0.40, 'duplicate': 0.10}


def _rate(numerator, denominator, target, upper=False):
    value = numerator / denominator if denominator else None
    return {'numerator': numerator, 'denominator': denominator,
            'value': value if denominator else 'N/A', 'target': target,
            'status': 'N/A' if not denominator else
                      'pass' if (value <= target if upper else value >= target) else 'miss'}


def quality(pack, review, config):
    """Aggregate a complete, separately supplied assessment, never candidate self-ratings."""
    from verify_pack import normalize_candidates, text
    from hashlib import sha256
    rows = normalize_candidates(pack)
    core = config['core']
    if not isinstance(core, dict) or not all(text(k) and text(v) for k,v in core.items()):
        raise ValueError('core must map IDs to distinct learning objectives')
    if len(set(core.values())) != len(core):
        raise ValueError('duplicate core descriptions')
    targets = {**DEFAULT_TARGETS, **config.get('targets', {})}
    if targets.keys() != DEFAULT_TARGETS.keys() or any(type(t) not in (int,float) or not 0 <= t <= 1 for t in targets.values()):
        raise ValueError('only optimization targets in [0,1] may be configured')
    if review is None:
        return {'status': 'pending', 'targets': targets}
    ids = {r['task_id'] for r in rows}
    if set(review) != ids or len(ids) != len(rows):
        raise ValueError('quality requires one review per question')
    axes = ('correct', 'supported', 'solvable', 'teaching', 'variation', 'duplicate')
    counts = dict.fromkeys((*axes, 'dependency'), 0)
    admitted, covered, cross = [], set(), 0
    for row in rows:
        tid = row['task_id']
        v = review[tid]
        if v['question_sha256'] != sha256(row['question'].encode()).hexdigest():
            raise ValueError(f'{tid}: review and prompt mismatch')
        if any(type(v.get(k)) is not bool for k in axes) or not text(v.get('reason')):
            raise ValueError(f'{tid}: incomplete quality review')
        claimed = row['task_type'] == 'cross_chapter' or bool(row['coverage_delta']['chapters'])
        if claimed and type(v.get('dependency')) is not bool:
            raise ValueError(f'{tid}: cross-chapter claim needs dependency review')
        if not claimed and 'dependency' in v and v['dependency'] is not False:
            raise ValueError(f'{tid}: non-cross-chapter item cannot pass dependency review')
        mapping = v['core_map']
        if not isinstance(mapping, dict) or not mapping.keys() <= core.keys():
            raise ValueError(f'{tid}: invalid core mapping')
        if any(j not in row.get('judgment_support', {}) for j in mapping.values()):
            raise ValueError(f'{tid}: core mapping cites unknown judgment_support')
        claimed = row['task_type'] == 'cross_chapter' or bool(row['coverage_delta']['chapters'])
        v.setdefault('dependency', False)
        cross += claimed
        if claimed and v['dependency']:
            counts['dependency'] += 1
        if v['dependency'] and not claimed:
            raise ValueError(f'{tid}: dependency without a cross-chapter claim')
        if v['variation'] and not text(v.get('new_obligation')):
            raise ValueError(f'{tid}: describe what the changed derivation requires')
        if v['duplicate'] and (v.get('duplicate_of') not in ids - {tid} or mapping or v['variation']):
            raise ValueError(f'{tid}: duplicate must identify another candidate and credit no core judgments')
        for k in ('correct','supported','solvable'):
            counts[k] += v[k]
        if v['duplicate']:
            counts['duplicate'] += 1
        eligible = (v['correct'] and v['supported'] and v['solvable'] and v['teaching']
                    and not v['duplicate'] and (not claimed or v['dependency']))
        if v['decision'] != 'pass':
            if mapping:
                raise ValueError(f'{tid}: rejected task may not credit core judgments')
            continue
        if not eligible:
            raise ValueError(f'{tid}: accepted task fails a quality gate')
        accepted = v['accepted_delta']['judgments']
        if any(j not in accepted or row['judgment_support'][j]['support_level'] == 'extension'
               for j in mapping.values()):
            raise ValueError(f'{tid}: core credit not supported by accepted judgments')
        covered.update(mapping)
        admitted.append(tid)
        counts['variation'] += v['variation']
    total = len(rows)
    hard = {k: _rate(counts[k], total, 1) for k in ('correct','supported','solvable')}
    hard['dependency'] = _rate(counts['dependency'], cross, 1)
    goals = {'core_coverage': _rate(len(covered), len(core), targets['core_coverage']),
             'variation': _rate(counts['variation'], len(admitted), targets['variation']),
             'duplicate': _rate(counts['duplicate'], total, targets['duplicate'], upper=True)}
    gaps = {}
    for key, metric in {**hard, **goals}.items():
        if metric['status'] != 'miss':
            continue
        note = config.get('explanations', {}).get(key, {})
        if not isinstance(note, dict) or not all(text(note.get(k)) for k in ('cause','supplement')):
            raise ValueError(f'{key}: add cause and supplement to explanations')
        gaps[key] = note
    return {'status':'reviewed', 'hard':hard, 'goals':goals, 'admitted':admitted,
            'covered_core': sorted(covered), 'missing_core': sorted(core.keys()-covered), 'gaps':gaps}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory')
    parser.add_argument('pack', nargs='?')
    parser.add_argument('--review')
    parser.add_argument('--allow-extensions', action='store_true', help='user explicitly requested extensions')
    args = parser.parse_args()
    try:
        pack = load(args.pack) if args.pack else None
        if args.review and not pack:
            raise ValueError('--review requires a pack')
        inventory = load(args.inventory)
        review = load(args.review) if args.review else None
        result = plan(inventory, pack, review, allow_extensions=args.allow_extensions)
        if 'quality' in inventory:
            if pack is None:
                raise ValueError('quality requires a pack')
            result['quality'] = quality(pack, review, inventory['quality'])
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
