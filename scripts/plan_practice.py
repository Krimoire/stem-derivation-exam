#!/usr/bin/env python3
"""Plan a diverse set of practice slots against a topic and reference profile."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from difflib import SequenceMatcher

from verify_pack import TASK_TYPES

SCHEMA = "stem-derivation/practice-plan/v1"
DIFFICULTY_AXES = (
    "modeling_steps", "free_parameters", "branching", "proof_burden", "transfer_distance"
)
COMBINATION_PATTERNS = {"serial", "parallel_merge", "joint_constraints", "branch_impact", "competition", "cross_model", "cross_chapter"}
COGNITIVE_OPERATIONS = {"compute", "derive", "choose_model", "compare", "diagnose", "prove", "construct_counterexample", "interpret", "design"}


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_list(value: Any, label: str, *, nonempty: bool = True) -> list[str]:
    if (not isinstance(value, list) or (nonempty and not value)
            or not all(_text(item) for item in value)
            or len(value) != len(set(value))):
        raise ValueError(f"{label} must be a list of distinct non-empty strings")
    return value


def _profile(value: Any, label: str) -> dict[str, int]:
    profile = _object(value, label)
    if set(profile) != set(DIFFICULTY_AXES):
        raise ValueError(f"{label} must specify exactly {', '.join(DIFFICULTY_AXES)}")
    if any(type(level) is not int or not 1 <= level <= 3 for level in profile.values()):
        raise ValueError(f"{label} values must be integer levels 1, 2, or 3")
    return profile


def _signature(value: Any, label: str) -> list[str]:
    signature = _object(value, label)
    steps = signature.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError(f"{label}.steps must be a non-empty list")
    fingerprints = []
    for index, raw in enumerate(steps):
        step = _object(raw, f"{label}.steps[{index}]")
        if not _text(step.get("operation")):
            raise ValueError(f"{label}.steps[{index}].operation is required")
        inputs = _string_list(step.get("input_judgments"), f"{label}.steps[{index}].input_judgments", nonempty=False)
        outputs = _string_list(step.get("output_judgments"), f"{label}.steps[{index}].output_judgments", nonempty=False)
        conditions = _string_list(step.get("conditions"), f"{label}.steps[{index}].conditions", nonempty=False)
        fingerprints.append(json.dumps({
            "operation": step["operation"].strip().casefold(),
            "input_judgments": sorted(inputs),
            "output_judgments": sorted(outputs),
            "conditions": sorted(conditions),
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return fingerprints


def _overlaps(signature, comparisons):
    matches = []
    for other_id, other in comparisons:
        match = SequenceMatcher(None, signature, other, autojunk=False).find_longest_match()
        if match.size:
            matches.append({"with": other_id, "shared_steps": match.size,
                            "start": match.a + 1, "other_start": match.b + 1,
                            "overlap_ratio": match.size / min(len(signature), len(other))})
    return matches


def _combination(value: Any, label: str, judgments: set[str], slot_judgments: set[str]) -> dict[str, Any] | None:
    if value is None:
        return None
    row = _object(value, label)
    patterns = _string_list(row.get("patterns"), f"{label}.patterns")
    if set(patterns) - COMBINATION_PATTERNS:
        raise ValueError(f"{label}.patterns contains unknown combination patterns")
    dependencies = row.get("necessary_dependencies")
    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError(f"{label}.necessary_dependencies must be a non-empty list")
    normalized = []
    seen = set()
    for i, dep_raw in enumerate(dependencies):
        dep = _object(dep_raw, f"{label}.necessary_dependencies[{i}]")
        source = _string_list(dep.get("source_judgments"), f"{label}.necessary_dependencies[{i}].source_judgments")
        target = _string_list(dep.get("target_judgments"), f"{label}.necessary_dependencies[{i}].target_judgments")
        unknown = (set(source) | set(target)) - judgments
        if unknown:
            raise ValueError(f"{label}.necessary_dependencies[{i}] has unknown judgments {sorted(unknown)}")
        undeclared = (set(source) | set(target)) - slot_judgments
        if undeclared:
            raise ValueError(f"{label}.necessary_dependencies[{i}] references judgments not declared by this slot: {sorted(undeclared)}")
        key = (tuple(source), tuple(target))
        if key in seen:
            raise ValueError(f"{label}.necessary_dependencies[{i}] duplicates a dependency")
        seen.add(key)
        if type(dep.get("removal_test")) is not bool:
            raise ValueError(f"{label}.necessary_dependencies[{i}].removal_test must be boolean")
        if not _text(dep.get("without_source")):
            raise ValueError(f"{label}.necessary_dependencies[{i}].without_source must explain what is lost")
        if not _text(dep.get("path_when_removed")):
            raise ValueError(f"{label}.necessary_dependencies[{i}].path_when_removed must describe whether another solution path remains")
        normalized.append({"source_judgments": source, "target_judgments": target,
                           "removal_test": dep["removal_test"], "without_source": dep["without_source"],
                           "path_when_removed": dep["path_when_removed"]})
    operations = _string_list(row.get("cognitive_operations"), f"{label}.cognitive_operations")
    if set(operations) - COGNITIVE_OPERATIONS:
        raise ValueError(f"{label}.cognitive_operations contains unknown operations")
    return {"patterns": patterns, "necessary_dependencies": normalized,
            "cognitive_operations": operations}


def _calculation_load(value: Any, label: str) -> dict[str, int] | None:
    if value is None:
        return None
    row = _object(value, label)
    required = ("scalar_operations", "vector_width", "matrix_multiply_sizes", "decimal_precision_digits")
    if set(row) != set(required):
        raise ValueError(f"{label} must specify exactly {', '.join(required)}")
    if any(type(row[key]) is not int or row[key] < 0 for key in required):
        raise ValueError(f"{label} values must be non-negative integers")
    return row

def _distance(left: dict[str, int], right: dict[str, int]) -> int:
    return sum(abs(left[axis] - right[axis]) for axis in DIFFICULTY_AXES)


def plan(document: dict[str, Any]) -> dict[str, Any]:
    if document.get("schema") != SCHEMA:
        raise ValueError(f"schema must be {SCHEMA}")
    topic = _object(document.get("topic"), "topic")
    if not _text(topic.get("id")) or not _text(topic.get("description")):
        raise ValueError("topic needs id and description")
    prerequisites = _string_list(topic.get("allowed_prerequisites"), "topic.allowed_prerequisites", nonempty=False)
    target = _profile(document["reference_profile"], "reference_profile") if "reference_profile" in document else None
    harder = document.get("allow_harder", False)
    if type(harder) is not bool:
        raise ValueError("allow_harder must be boolean")
    budget = document.get("question_budget")
    if type(budget) is not int or budget < 1:
        raise ValueError("question_budget must be a positive integer")
    tolerance = document.get("max_axis_distance", 1)
    if type(tolerance) is not int or not 0 <= tolerance <= 2:
        raise ValueError("max_axis_distance must be an integer from 0 to 2")

    raw_judgments = _object(document.get("target_judgments"), "target_judgments")
    if not raw_judgments:
        raise ValueError("target_judgments must not be empty")
    judgments: dict[str, dict[str, Any]] = {}
    for judgment_id, raw in raw_judgments.items():
        row = _object(raw, f"target_judgments.{judgment_id}")
        if not _text(judgment_id) or not _text(row.get("description")) or not _text(row.get("axis")):
            raise ValueError(f"target_judgments.{judgment_id} needs description and axis")
        priority = row.get("priority", 1)
        if type(priority) is not int or priority < 1:
            raise ValueError(f"target_judgments.{judgment_id}.priority must be a positive integer")
        judgments[judgment_id] = {"description": row["description"], "axis": row["axis"], "priority": priority}

    slots = document.get("candidates")
    if not isinstance(slots, list) or not slots:
        raise ValueError("candidates must be a non-empty list of proposed question slots")
    candidates = []
    excluded = {}
    seen = set()
    for index, raw in enumerate(slots):
        row = _object(raw, f"candidates[{index}]")
        slot_id = row.get("slot_id")
        if not _text(slot_id) or slot_id in seen:
            raise ValueError(f"candidates[{index}].slot_id must be unique non-empty text")
        seen.add(slot_id)
        if not _text(row.get("task_type")) or row['task_type'] not in TASK_TYPES:
            raise ValueError(f"{slot_id}: unknown task_type")
        covered = _string_list(row.get("judgments"), f"{slot_id}.judgments")
        unknown = set(covered) - judgments.keys()
        if unknown:
            raise ValueError(f"{slot_id}: unknown target judgments {sorted(unknown)}")
        profile = _profile(row.get('difficulty_profile'), f'{slot_id}.difficulty_profile') if target or 'difficulty_profile' in row else None
        signature = _signature(row.get('derivation_signature'), f'{slot_id}.derivation_signature')
        composition = _combination(row.get('composition'), f'{slot_id}.composition', set(judgments), set(covered))
        calculation_load = _calculation_load(row.get('calculation_load'), f'{slot_id}.calculation_load')
        axis = row.get('coverage_axis')
        if axis not in {judgments[j]['axis'] for j in covered}:
            raise ValueError(f'{slot_id}: coverage_axis must match a claimed judgment')
        if target:
            diff = {k: profile[k] - target[k] for k in target}
            if (max(map(abs, diff.values())) > tolerance or
                    sum(max(0, d) for d in diff.values()) > int(harder)):
                excluded[slot_id] = diff
                continue
        candidates.append({'slot_id':slot_id, 'task_type':row['task_type'], 'judgments':covered,
                           'distance': _distance(profile, target) if target else 0,
                           'signature':signature, 'coverage_axis':axis,
                           'composition':composition, 'calculation_load':calculation_load})

    prior = document.get("prior_signatures", [])
    if not isinstance(prior, list):
        raise ValueError("prior_signatures must be a list")
    prior_signatures = []
    for index, raw in enumerate(prior):
        row = _object(raw, f"prior_signatures[{index}]")
        if not _text(row.get('id')) or row['id'] in seen:
            raise ValueError(f'prior_signatures[{index}].id must be unique')
        seen.add(row['id'])
        prior_signatures.append((row["id"], _signature(row.get("derivation_signature"), f"prior_signatures[{index}].derivation_signature")))

    selected = []
    covered = set()
    used_axes = set()
    comparisons = prior_signatures.copy()
    while len(selected) < budget:
        best = None
        for slot in candidates:
            new = set(slot['judgments']) - covered
            if not new:
                continue
            axes = {judgments[j]['axis'] for j in new}
            gain = sum(judgments[j]['priority'] for j in new)
            matches = _overlaps(slot['signature'], comparisons)
            overlap = max((match['overlap_ratio'] for match in matches), default=0)
            rank = (gain, len(axes - used_axes), -slot['distance'], -overlap)
            if best is None or rank > best[0]:
                best = rank, slot, new, axes, matches
        if best is None:
            break
        _, slot, new, axes, matches = best
        selected.append({'slot_id':slot['slot_id'], 'task_type':slot['task_type'],
                         'coverage_axis':slot['coverage_axis'], 'new_judgments':sorted(new),
                         'difficulty_distance':slot['distance'] if target else None,
                         'shared_subchains':matches,
                         'composition':slot['composition'],
                         'calculation_load':slot['calculation_load']})
        comparisons.append((slot['slot_id'], slot['signature']))
        covered.update(new)
        used_axes.update(axes)

    uncovered = sorted(judgments.keys() - covered)
    gaps = []
    for jid in uncovered:
        if any(jid in slot['judgments'] for slot in candidates):
            reason, suggestion = 'budget', '调换题槽或增加题量预算'
        elif any(jid in slot['judgments'] for slot in slots):
            reason, suggestion = 'difficulty', '拆分推理或补充同档范例'
        else:
            reason, suggestion = 'no_slot', '补充该判断的适用条件、材料或候选题槽'
        gaps.append({'judgment':jid, 'description':judgments[jid]['description'],
                     'reason':reason, 'supplement':suggestion})
    return {"schema": "stem-derivation/practice-plan-result/v1", "topic": topic["id"],
            "reference_profile": target, "allowed_prerequisites": prerequisites,
            "question_budget": budget, "selected": selected, "excluded_by_difficulty": excluded,
            "covered_axes": sorted(used_axes), "covered_judgments": sorted(covered),
            "uncovered_judgments": uncovered, "coverage_rate": len(covered) / len(judgments),
            "gaps": gaps,
            "notes": ["Selection is a planning hint, not a correctness or duplication verdict.",
                      "Combination patterns, deletion tests, cognitive operations, and hand-calculation load are candidate declarations only; a human reviewer must verify actual necessity and feasibility.",
                      "Shared derivation steps are reported for human comparison; only a full reusable solution with no new judgment is a substantive duplicate."]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", help="practice-plan/v1 JSON")
    parser.add_argument("--output", help="write result JSON here; default stdout")
    args = parser.parse_args()
    try:
        with Path(args.plan).open(encoding="utf-8") as handle:
            document = json.load(handle)
        if not isinstance(document, dict):
            raise ValueError("input must be a JSON object")
        result = plan(document)
        output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with Path(args.output).open("x", encoding="utf-8") as handle:
                handle.write(output)
        else:
            print(output, end="")
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
