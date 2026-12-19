#!/usr/bin/env python3
"""Join student questions and draft solutions by task ID without grading them."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCHEMA = "stem-derivation/pack/v1"
QUESTION_REQUIRED = {"task_id", "question"}
SOLUTION_REQUIRED = {
    "task_id",
    "candidate_solution",
    "scoring_points",
    "accepted_solution_paths",
    "support_level",
    "support_evidence",
    "coverage_delta",
    "status",
}


def load(path: str) -> Any:
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def records(value: Any, key: str) -> list[dict[str, Any]]:
    rows = value.get(key) if isinstance(value, dict) else value
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{key} must be a list of objects")
    return rows


def merge(question_value: Any, solution_value: Any) -> dict[str, Any]:
    if any(isinstance(doc, dict) and 'allow_extensions' in doc for doc in (question_value, solution_value)):
        raise ValueError('allow_extensions is caller-controlled, not a question or solution field')
    questions = records(question_value, "questions")
    solutions = records(solution_value, "solutions")
    errors: list[str] = []
    if not questions:
        errors.append("questions file must contain a non-empty list")
    if not solutions:
        errors.append("solutions file must contain a non-empty list")

    question_map: dict[str, dict[str, Any]] = {}
    solution_map: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(questions):
        task_id = item.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            errors.append(f"questions[{index}].task_id is required")
            continue
        if task_id in question_map:
            errors.append(f"duplicate question task_id: {task_id}")
        question_map[task_id] = item
        if set(item) - QUESTION_REQUIRED:
            errors.append(f"{task_id}: student record may contain only task_id and question")
        for field in sorted(QUESTION_REQUIRED - set(item)):
            errors.append(f"questions[{index}] missing {field}")
    for index, item in enumerate(solutions):
        task_id = item.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            errors.append(f"solutions[{index}].task_id is required")
            continue
        if task_id in solution_map:
            errors.append(f"duplicate solution task_id: {task_id}")
        solution_map[task_id] = item
        if "question" in item or "题面" in item or "题目" in item:
            errors.append(f"{task_id}: solution cannot override the question")
        for field in sorted(SOLUTION_REQUIRED - set(item)):
            errors.append(f"solutions[{index}] missing {field}")
        if item.get("status") != "draft":
            errors.append(f"solutions[{index}] status must be draft")

    missing_solutions = sorted(set(question_map) - set(solution_map))
    extra_solutions = sorted(set(solution_map) - set(question_map))
    if missing_solutions:
        errors.append("missing solutions: " + ", ".join(missing_solutions))
    if extra_solutions:
        errors.append("solutions without questions: " + ", ".join(extra_solutions))
    if errors:
        raise ValueError("; ".join(errors))

    candidates: list[dict[str, Any]] = []
    for task_id, question in question_map.items():
        merged = dict(question)
        merged.update(solution_map[task_id])
        merged["task_id"] = task_id
        candidates.append(merged)
    metadata = solution_value if isinstance(solution_value, dict) else {}
    sources = {obj.get(key) for obj in (question_value, solution_value) if isinstance(obj, dict)
               for key in ("source_material", "source") if isinstance(obj.get(key), str) and obj[key]}
    if len(sources) > 1:
        raise ValueError("source material mismatch")
    return {
        "schema": SCHEMA,
        "status": "draft",
        "source_material": next(iter(sources), None),
        "inventory": metadata.get("inventory"),
        "gaps": metadata.get("gaps", []),
        "candidates": candidates,
        "handoff": {
            "question_count": len(questions),
            "solution_count": len(solutions),
            "mathematical_verification": "not performed by merge_pack",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions")
    parser.add_argument("solutions")
    parser.add_argument("output")
    parser.add_argument("--source-material", help="source material used for this pack")
    parser.add_argument('--allow-extensions', action='store_true', help='user explicitly requested extensions')
    args = parser.parse_args()
    try:
        merged = merge(load(args.questions), load(args.solutions))
        merged['allow_extensions'] = args.allow_extensions
        if args.source_material:
            if merged["source_material"] and Path(merged["source_material"]).resolve() != Path(args.source_material).resolve():
                raise ValueError("source material mismatch")
            merged["source_material"] = args.source_material
        if not merged["source_material"]:
            raise ValueError("provide --source-material")
        with Path(args.output).open("x", encoding="utf-8") as handle:
            json.dump(merged, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps({"valid": True, "output": args.output, "count": len(merged["candidates"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
