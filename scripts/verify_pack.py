#!/usr/bin/env python3
"""Validate draft question packs against the skill's task contract."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

SCHEMA = "stem-derivation/pack/v1"
WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
TASK_TYPES = {
    "derive",
    "condition_change",
    "inverse",
    "invariance",
    "error_diagnosis",
    "information_sufficiency",
    "measurement_design",
    "cross_chapter",
}
SUPPORT_LEVELS = {"explicit", "derivable", "extension", "unsupported"}
INFORMATION_STATUSES = {"determined", "underdetermined", "determined_by_design"}
COVERAGE_KEYS = ("judgments", "nodes", "edges", "operations", "families", "chapters")
REQUIRED = {
    "task_id",
    "task_type",
    "graph_scope",
    "knowns",
    "targets",
    "expected_operations",
    "scoring_points",
    "accepted_solution_paths",
    "support_level",
    "support_evidence",
    "judgment_support",
    "coverage_delta",
    "question",
    "candidate_solution",
    "status",
}


def load(path: str) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("pack must be a JSON object")
    return value


def text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def nonempty_list(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(map(text, value))


def normalize_candidates(pack: dict[str, Any]) -> list[Any]:
    """Return canonical candidate records without compatibility coercions."""
    candidates = pack.get('candidates')
    return candidates if isinstance(candidates, list) else []


LEVELS = ('explicit', 'derivable', 'extension')


def _support(item, judgments, prefix, errors):
    sources = {}
    rows = item.get('support_evidence')
    if not isinstance(rows, list) or not rows:
        errors.append(f'{prefix}.support_evidence must be a non-empty object list')
        rows = []
    for index, row in enumerate(rows):
        label = f'{prefix}.support_evidence[{index}]'
        if not isinstance(row, dict) or not all(text(row.get(k)) for k in ('evidence_id', 'source', 'role', 'claim')):
            errors.append(f'{label} needs evidence_id, source, support_level, role, and claim')
            continue
        evidence_id, level = row['evidence_id'], row.get('support_level')
        if level not in LEVELS or evidence_id in sources:
            errors.append(f'{label}: invalid level or duplicate evidence_id {evidence_id}')
            continue
        sources[evidence_id] = level
    records = item.get('judgment_support')
    if not isinstance(records, dict) or set(records) != set(judgments):
        errors.append(f'{prefix}: judgment_support keys must exactly match coverage_delta.judgments')
        return
    levels = list(sources.values())
    for jid, rec in records.items():
        label = f'{prefix}.judgment_support[{jid}]'
        if not isinstance(rec, dict) or rec.get('support_level') not in LEVELS or not text(rec.get('claim')):
            errors.append(f'{label}: invalid support_level or claim')
            continue
        refs = rec.get('evidence')
        if not nonempty_list(refs) or not set(refs) <= sources.keys():
            errors.append(f'{label}.evidence must be an array of declared evidence_id values')
            continue
        level = rec['support_level']
        if any(LEVELS.index(sources[ref]) > LEVELS.index(level) for ref in refs):
            errors.append(f'{label} understates cited support')
        levels.append(level)
    if levels and item.get('support_level') != max(levels, key=LEVELS.index):
        errors.append(f'{prefix}.support_level must match the highest required level')


def _material_values(row, key, values):
    if key == 'judgments':
        return [j for j in values if row['judgment_support'][j]['support_level'] in LEVELS[:2]]
    return values if row['support_level'] in LEVELS[:2] else []


def validate_source_material(pack: dict[str, Any]) -> list[str]:
    source = pack.get("source_material")
    if not isinstance(source, str) or not source:
        return ["source_material must name the exact material file used by the pack"]
    source_path = Path(source)
    candidates = [source_path] if source_path.is_absolute() else [Path.cwd() / source_path, WORKSPACE_ROOT / source_path]
    for path in candidates:
        if path.is_file():
            with path.open('rb') as handle:
                if any(block.strip() for block in iter(lambda: handle.read(4096), b'')):
                    return []
            return [f"empty source_material: {source}"]
    return [f"source_material does not exist: {source}"]


def check_scope(pack, allow_extensions):
    if pack.get('allow_extensions', False) is not allow_extensions:
        raise ValueError('pack allow_extensions disagrees with caller scope')


def validate(pack: dict[str, Any], min_types: int = 1, *, allow_extensions: bool = False) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    errors.extend(validate_source_material(pack))
    if pack.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    if pack.get("status") != "draft":
        errors.append("pack status must be draft")
    check_scope(pack, allow_extensions)
    inventory = pack.get("inventory")
    if not isinstance(inventory, dict) or not inventory or not all(text(k) and text(v) for k, v in inventory.items()):
        errors.append("inventory must map judgment IDs to descriptions")
        inventory = {}
    if pack.get("gaps") != [] and not nonempty_list(pack.get("gaps")):
        errors.append("gaps must be an array of text")
    if 'questions' in pack:
        errors.append('merge the student questions into candidates before validating')
    candidates = normalize_candidates(pack)
    if not candidates:
        errors.append('candidates must be a non-empty list')

    seen_ids: set[str] = set()
    task_types: set[str] = set()
    families: dict[str, list[str]] = {}
    coverage = {key: set() for key in COVERAGE_KEYS}
    for index, item in enumerate(candidates):
        prefix = f"candidates[{index}]"
        error_start = len(errors)
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = sorted(REQUIRED - set(item))
        errors.extend(f"{prefix} missing {key}" for key in missing)
        task_id = item.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            errors.append(f"{prefix}.task_id must be a non-empty string")
        elif task_id in seen_ids:
            errors.append(f"duplicate task_id: {task_id}")
        else:
            seen_ids.add(task_id)
        task_type = item.get("task_type")
        if not text(task_type) or task_type not in TASK_TYPES:
            errors.append(f"{prefix}.task_type invalid: {task_type}")
        if item.get("status") != "draft":
            errors.append(f"{prefix}.status must be draft")
        for key in ("graph_scope", "knowns", "targets", "expected_operations", "scoring_points", "accepted_solution_paths"):
            if not nonempty_list(item.get(key)):
                errors.append(f"{prefix}.{key} must be a non-empty list")
        if not isinstance(item.get("question"), str) or not item["question"].strip():
            errors.append(f"{prefix}.question must be non-empty text")
        solution = item.get("candidate_solution")
        if not (text(solution) or nonempty_list(solution) or
                (isinstance(solution, dict) and solution and all(map(text, solution.values())))):
            errors.append(f"{prefix}.candidate_solution needs non-empty text for every part")
        support = item.get("support_level")
        if not text(support) or support not in SUPPORT_LEVELS or support == "unsupported":
            errors.append(f"{prefix}: unsupported or invalid support belongs in gaps")
        elif support == 'extension' and not allow_extensions:
            errors.append(f'{prefix}: caller did not permit extensions; move the unsupported direction to gaps')
        info = item.get("information_status")
        if not text(info) or info not in INFORMATION_STATUSES:
            errors.append(f"{prefix}.information_status invalid: {info}")
        if item.get("constraints") != [] and not nonempty_list(item.get("constraints")):
            errors.append(f"{prefix}.constraints must be an array of text")
        operations = item.get("expected_operations")
        if not nonempty_list(operations):
            operations = []
        nested = {'unknowns', 'independent_relations', 'boundary_conditions', 'free_parameters',
                  'counterexample', 'design_controls', 'observables', 'elimination_steps'}
        misplaced = nested.intersection(item)
        if misplaced:
            errors.append(f'{prefix}: move {sorted(misplaced)} into identifiability_check')
        if task_type in ('information_sufficiency', 'measurement_design') or info in ('underdetermined', 'determined_by_design'):
            check = item.get("identifiability_check")
            if not isinstance(check, dict):
                errors.append(f"{prefix}.identifiability_check is required")
                check = {}
            for field in ("unknowns", "independent_relations", "boundary_conditions"):
                if not nonempty_list(check.get(field)):
                    errors.append(f"{prefix}.identifiability_check.{field} must be non-empty")
            if info == "underdetermined":
                counterexample = check.get("counterexample")
                free_parameters = check.get("free_parameters")
                cases = counterexample.get("cases") if isinstance(counterexample, dict) else None
                valid_counterexample = (
                    isinstance(cases, list) and len(cases) >= 2
                    and all(isinstance(case, dict) and isinstance(case.get('parameters'), dict)
                            and case['parameters'] and isinstance(case.get('observables'), dict)
                            and case['observables'] for case in cases)
                    and all(case['parameters'].keys() == cases[0]['parameters'].keys()
                            and case['observables'] == cases[0]['observables'] for case in cases[1:])
                    and any(case['parameters'] != cases[0]['parameters'] for case in cases[1:])
                )
                if not nonempty_list(free_parameters) or not valid_counterexample:
                    errors.append(f"{prefix}: underdetermined claims need free_parameters and a concrete counterexample")
            if info == 'determined_by_design' or task_type == 'measurement_design':
                for field in ('design_controls', 'observables', 'elimination_steps'):
                    if not nonempty_list(check.get(field)):
                        errors.append(f'{prefix}.identifiability_check.{field} is required')
        if task_type == "condition_change":
            for key in ("target_subgraph", "new_obligations"):
                if not nonempty_list(item.get(key)):
                    errors.append(f"{prefix}: condition_change requires {key}")
            if not text(item.get("recovery_condition")) or "replace_subchain" not in operations:
                errors.append(f"{prefix}: require recovery_condition and replace_subchain")
        if task_type == "cross_chapter" and ("compose" not in operations or not text(item.get("dependency_evidence"))):
            errors.append(f"{prefix}: require compose and dependency_evidence")
        delta = item.get("coverage_delta")
        if not isinstance(delta, dict):
            errors.append(f'{prefix}.coverage_delta must be an object')
            continue
        judgments = delta.get('judgments')
        if nonempty_list(judgments):
            if len(set(judgments)) != len(judgments):
                errors.append(f'{prefix}: duplicate judgment IDs within candidate')
            _support(item, judgments, prefix, errors)
        candidate_families = []
        for key in COVERAGE_KEYS:
            values = delta.get(key)
            if key == "chapters" and task_type != "cross_chapter" and values == []:
                continue
            if key == "judgments" and values == []:
                errors.append(f"{prefix}.coverage_delta.judgments cannot be empty")
                continue
            if not nonempty_list(values):
                errors.append(f"{prefix}.coverage_delta.{key} needs non-empty text items")
                continue
            if key == "judgments":
                unknown = set(values).difference(inventory)
                if unknown:
                    errors.append(f"{prefix}: unknown judgments {sorted(unknown)}")
            if key == "families":
                candidate_families.extend(values)
        if len(errors) == error_start:
            task_types.add(task_type)
            for family in candidate_families:
                families.setdefault(family, []).append(str(task_id))
            for key in COVERAGE_KEYS:
                coverage[key].update(_material_values(item, key, delta[key]))

    if inventory.keys() - coverage['judgments'] and not pack.get('gaps'):
        errors.append('uncovered judgments need a gap explanation')
    if len(task_types) < min_types:
        errors.append(f"pack needs at least {min_types} distinct task types; got {len(task_types)}")
    duplicate_families = {family: ids for family, ids in families.items() if len(ids) > 1}
    if duplicate_families:
        warnings.append("multiple candidates share a family; review for near-duplicate coverage: " + json.dumps(duplicate_families, ensure_ascii=False))
    summary = {
        "candidate_count": len(candidates),
        "task_types": sorted(task_types),
        "family_count": len(families),
        "claimed_coverage": {key: sorted(values) for key, values in coverage.items()},
        "unclaimed": sorted(inventory.keys() - coverage['judgments']),
        "mathematical_verification": "not_checked",
        "duplicate_families": duplicate_families,
    }
    return errors, warnings, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack")
    parser.add_argument("--min-types", type=int, default=1)
    parser.add_argument('--allow-extensions', action='store_true', help='user explicitly requested extensions')
    args = parser.parse_args()
    try:
        pack = load(args.pack)
        errors, warnings, summary = validate(pack, max(1, args.min_types), allow_extensions=args.allow_extensions)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)], "warnings": []}, ensure_ascii=False, indent=2))
        return 1
    result = {"valid": not errors, "errors": errors, "warnings": warnings, "summary": summary}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
