#!/usr/bin/env python3
"""Check that derivation transforms and revision impacts have an audit trail."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from graphlib import CycleError, TopologicalSorter


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _ids(row, key, *, optional=False):
    values = row.get(key)
    if (not isinstance(values, list) or (not optional and not values)
            or not all(map(_text, values)) or len(values) != len(set(values))):
        raise ValueError(f'{key}: expected distinct nonblank strings')
    return set(values)


def _graph(steps):
    if not isinstance(steps, list) or not steps:
        raise ValueError('steps: nonempty dependency graph required')
    parents = {}
    for step in steps:
        if not isinstance(step, dict) or not _text(step.get('id')) or step['id'] in parents:
            raise ValueError('steps: missing or duplicate id')
        parents[step['id']] = _ids(step, 'depends_on', optional=True)
    unknown = set().union(*parents.values()) - parents.keys()
    if unknown:
        raise ValueError(f'unknown dependencies: {sorted(unknown)}')
    try:
        order = list(TopologicalSorter(parents).static_order())
    except CycleError as exc:
        raise ValueError(f'cycle: {exc.args[1]}') from exc
    return parents, order


def _revision(row):
    parents, order = _graph(row.get('steps'))
    changed = _ids(row, 'direct_changes')
    affected = _ids(row, 'affected_downstream', optional=True)
    checked = _ids(row, 'recomputed')
    unknown = (changed | affected | checked) - parents.keys()
    if unknown:
        raise ValueError(f'unknown step IDs: {sorted(unknown)}')
    closure = changed.copy()
    for step in order:
        if not parents[step].isdisjoint(closure):
            closure.add(step)
    if affected != closure - changed:
        raise ValueError(f'affected_downstream: expected {sorted(closure - changed)}')
    if not closure <= checked:
        raise ValueError(f'missing recomputation: {sorted(closure - checked)}')
    evidence = _ids(row, 'upstream_evidence', optional=True)
    missing = evidence - _ids(row, 'updated_decisions', optional=True)
    if missing:
        raise ValueError(f'missing evidence reassessment: {sorted(missing)}')


def _transform(row):
    if not _text(row.get('operation')):
        raise ValueError('operation required')
    for field in ('original_domain', 'transformed_domain', 'validity_conditions', 'endpoint_mapping'):
        _ids(row, field)
    _ids(row, 'excluded_cases', optional=True)
    claims = _ids(row, 'proof_obligations')
    proofs = row.get('proofs')
    if not isinstance(proofs, dict) or proofs.keys() != claims or not all(map(_text, proofs.values())):
        raise ValueError('proofs: supply evidence for each proof_obligations entry')
    record_specs = {
        'object_checks': ('object', 'requirements', 'domain', 'verification', 'conclusion'),
        'degenerate_cases': ('case', 'original_substitution', 'transformed_behavior', 'conclusion'),
        'extrema_checks': ('candidate', 'domain_position', 'available_sides', 'value_comparison',
                           'local_status', 'global_status'),
    }
    for field, required in record_specs.items():
        if field not in row:
            continue
        records = row[field]
        if not isinstance(records, list) or not records:
            raise ValueError(f'{field}: expected a nonempty array when supplied')
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise ValueError(f'{field}[{index}]: expected an object')
            for key in required:
                value = record.get(key)
                valid = (_ids(record, key) if key == 'requirements' else _text(value))
                if not valid:
                    raise ValueError(f'{field}[{index}].{key}: required')


def validate(document):
    errors = []
    for key, identity, check in [('transforms', 'step_id', _transform),
                                 ('revisions', 'revision_id', _revision)]:
        rows = document.get(key)
        if not isinstance(rows, list):
            errors.append(f'{key} must be an array')
            continue
        seen = set()
        for index, row in enumerate(rows):
            try:
                if not isinstance(row, dict) or not _text(row.get(identity)) or row[identity] in seen:
                    raise ValueError(f'missing or duplicate {identity}')
                seen.add(row[identity])
                check(row)
            except ValueError as exc:
                errors.append(f'{key}[{index}]: {exc}')
    if not errors and not (document['transforms'] or document['revisions']):
        errors.append('empty audit')
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", help="JSON object with transforms and revisions arrays")
    args = parser.parse_args()
    try:
        with Path(args.audit).open(encoding="utf-8") as handle:
            document = json.load(handle)
        if not isinstance(document, dict):
            raise ValueError("audit must be a JSON object")
        errors = validate(document)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        errors = [str(exc)]
    print(json.dumps({'valid': not errors, 'errors': errors, 'mathematical_verification': 'not_checked'}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
