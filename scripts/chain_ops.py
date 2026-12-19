#!/usr/bin/env python3
"""Validate and transform typed derivation DAGs.

The module deliberately checks graph contracts only. It does not claim that a
physical equation is true; that remains an independent review responsibility.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

SCHEMA = "stem-derivation/graph/v1"
EDGE_KINDS = {"derives", "uses", "assumes", "feeds"}


def load_json(path: str | Path) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def _ports(node: dict[str, Any], key: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    values = node.get(key, [])
    if not isinstance(values, list):
        return result
    for port in values:
        if isinstance(port, dict) and isinstance(port.get("name"), str):
            result[port["name"]] = port
    return result


def _port_name(edge: dict[str, Any], side: str) -> str | None:
    direct = edge.get(f"{side}_port")
    if isinstance(direct, str):
        return direct
    ports = edge.get("ports")
    if isinstance(ports, list) and len(ports) == 2 and all(isinstance(x, str) for x in ports):
        return ports[0 if side == "from" else 1]
    return None


def _node_index(graph: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {node["id"]: node for node in graph.get("nodes", []) if isinstance(node, dict) and isinstance(node.get("id"), str)}


def _evidence(*graphs):
    records = {}
    for graph in graphs:
        evidence = graph.get('evidence')
        if not isinstance(evidence, list) or not evidence:
            raise ValueError('graph needs an evidence list')
        for entry in evidence:
            key = entry.get('id') if isinstance(entry, dict) else entry
            if not isinstance(key, str) or not key.strip():
                raise ValueError('invalid evidence id')
            if key in records and records[key] != entry:
                raise ValueError(f'conflicting evidence: {key}')
            records[key] = entry
    return records


def validate_graph(graph: dict[str, Any], *, allow_external: bool = False) -> list[str]:
    errors: list[str] = []
    if graph.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    if not isinstance(graph.get("graph_id"), str) or not graph["graph_id"]:
        errors.append("graph_id must be a non-empty string")

    try:
        evidence_ids = _evidence(graph).keys()
    except ValueError as exc:
        errors.append(str(exc))
        evidence_ids = ()
    raw_nodes = graph.get("nodes")
    if not isinstance(raw_nodes, list) or not raw_nodes:
        errors.append("nodes must be a non-empty list")
        raw_nodes = []
    nodes: dict[str, dict[str, Any]] = {}
    for index, node in enumerate(raw_nodes):
        if not isinstance(node, dict):
            errors.append(f"nodes[{index}] must be an object")
            continue
        node_id = node.get("id")
        if not isinstance(node_id, str) or not node_id:
            errors.append(f"nodes[{index}].id must be a non-empty string")
            continue
        if node_id in nodes:
            errors.append(f"duplicate node id: {node_id}")
        nodes[node_id] = node
        for key in ("inputs", "outputs"):
            ports = node.get(key, [])
            if not isinstance(ports, list):
                errors.append(f"node {node_id}.{key} must be a list")
                continue
            names: set[str] = set()
            for port_index, port in enumerate(ports):
                if not isinstance(port, dict):
                    errors.append(f"node {node_id}.{key}[{port_index}] must be an object")
                    continue
                name, port_type, unit = port.get("name"), port.get("type"), port.get("unit")
                if not isinstance(name, str) or not name:
                    errors.append(f"node {node_id}.{key}[{port_index}].name is required")
                elif name in names:
                    errors.append(f"duplicate {key[:-1]} port {node_id}.{name}")
                else:
                    names.add(name)
                if not isinstance(port_type, str) or not port_type:
                    errors.append(f"node {node_id}.{key}[{port_index}].type is required")
                if not isinstance(unit, str) or not unit:
                    errors.append(f"node {node_id}.{key}[{port_index}].unit is required")
        evidence = node.get("evidence", [])
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"node {node_id} needs at least one evidence id")
        elif any(not isinstance(ref, str) or ref not in evidence_ids for ref in evidence):
            errors.append(f"node {node_id} references unknown evidence")

    connected = set()
    raw_edges = graph.get("edges")
    if not isinstance(raw_edges, list):
        errors.append("edges must be a list")
        raw_edges = []
    adjacency: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    for index, edge in enumerate(raw_edges):
        if not isinstance(edge, dict):
            errors.append(f"edges[{index}] must be an object")
            continue
        source, target, kind = edge.get("from"), edge.get("to"), edge.get("kind")
        if not all(isinstance(value, str) for value in (source, target, kind)):
            errors.append(f'edges[{index}] needs from, to and kind')
            continue
        if source not in nodes and not allow_external:
            errors.append(f"edges[{index}] unknown from node: {source}")
        if target not in nodes and not allow_external:
            errors.append(f"edges[{index}] unknown to node: {target}")
        if source == target and source in nodes:
            errors.append(f"self-loop at node: {source}")
        if kind not in EDGE_KINDS:
            errors.append(f"edges[{index}] invalid kind: {kind}")
        if source in nodes and target in nodes:
            adjacency[source].append(target)
            from_port = _port_name(edge, "from")
            to_port = _port_name(edge, "to")
            if not from_port or not to_port:
                errors.append(f'edges[{index}] requires explicit port names')
                continue
            if (target, to_port) in connected:
                errors.append(f'duplicate input connection: {target}.{to_port}')
            connected.add((target, to_port))
            if from_port is not None and from_port not in _ports(nodes[source], "outputs"):
                errors.append(f"edges[{index}] unknown output port {source}.{from_port}")
            if to_port is not None and to_port not in _ports(nodes[target], "inputs"):
                errors.append(f"edges[{index}] unknown input port {target}.{to_port}")
            if from_port is not None and to_port is not None:
                source_port = _ports(nodes[source], "outputs").get(from_port)
                target_port = _ports(nodes[target], "inputs").get(to_port)
                if source_port and target_port and (
                    source_port.get("type") != target_port.get("type")
                    or source_port.get("unit") != target_port.get("unit")
                ):
                    errors.append(
                        f"incompatible edge ports {source}.{from_port} -> {target}.{to_port}"
                    )

    if not allow_external:
        for node_id, node in nodes.items():
            for name, port in _ports(node, 'inputs').items():
                if (node_id, name) not in connected and port.get('external') is not True:
                    errors.append(f'unbound input: {node_id}.{name}')

    # A DFS reports a concrete cycle path instead of merely failing topological sort.
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node_id: str, path: list[str]) -> None:
        if node_id in visiting:
            cycle_start = path.index(node_id) if node_id in path else 0
            errors.append("cycle: " + " -> ".join(path[cycle_start:] + [node_id]))
            return
        if node_id in visited:
            return
        visiting.add(node_id)
        for child in adjacency.get(node_id, []):
            visit(child, path + [node_id])
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in nodes:
        visit(node_id, [])
    return errors


def _find_port(graph: dict[str, Any], node_id: str, port_name: str, key: str) -> dict[str, Any] | None:
    node = _node_index(graph).get(node_id)
    if not node:
        return None
    return _ports(node, key).get(port_name)


def _replace_edges(
    graph: dict[str, Any],
    target_nodes: set[str],
    input_bindings: list[dict[str, Any]],
    output_bindings: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    result: list[dict[str, Any]] = []

    def match(binding_list: list[dict[str, Any]], edge: dict[str, Any], side: str) -> dict[str, Any] | None:
        old_key = "old_to" if side == "input" else "old_from"
        old_port_key = "old_port"
        edge_node = edge.get("to" if side == "input" else "from")
        edge_port = _port_name(edge, "to" if side == "input" else "from")
        candidates = [b for b in binding_list if b.get(old_key) == edge_node]
        if edge_port is not None:
            candidates = [b for b in candidates if b.get(old_port_key) in (None, edge_port)]
        return candidates[0] if len(candidates) == 1 else None

    for edge in graph.get("edges", []):
        source_in = edge.get("from") in target_nodes
        target_in = edge.get("to") in target_nodes
        if source_in and target_in:
            continue
        updated = copy.deepcopy(edge)
        if 'ports' in updated:
            updated.update(from_port=_port_name(edge, 'from'), to_port=_port_name(edge, 'to'))
            del updated['ports']
        if target_in:
            binding = match(input_bindings, edge, "input")
            if binding is None:
                errors.append(f"missing input binding for boundary edge to {edge.get('to')}")
            else:
                updated["to"] = binding.get("new_to")
                if binding.get("new_port") is not None:
                    updated["to_port"] = binding["new_port"]
                    updated.pop("ports", None)
        if source_in:
            binding = match(output_bindings, edge, "output")
            if binding is None:
                errors.append(f"missing output binding for boundary edge from {edge.get('from')}")
            else:
                updated["from"] = binding.get("new_from")
                if binding.get("new_port") is not None:
                    updated["from_port"] = binding["new_port"]
                    updated.pop("ports", None)
        result.append(updated)
    return result, errors


def replace_subchain(graph: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    errors = validate_graph(graph)
    if errors:
        raise ValueError('; '.join(errors))
    target_nodes = spec.get("target_nodes")
    replacement = spec.get("replacement")
    if not isinstance(target_nodes, list) or not target_nodes or not all(isinstance(x, str) for x in target_nodes):
        errors.append("target_nodes must be a non-empty list of node ids")
        target_nodes = []
    original_nodes = _node_index(graph)
    if len(set(target_nodes)) != len(target_nodes):
        errors.append("target_nodes must not contain duplicates")
    for node_id in target_nodes:
        if node_id not in original_nodes:
            errors.append(f"target node does not exist: {node_id}")
    if len(target_nodes) > 1:
        target_set = set(target_nodes)
        neighbors = {node_id: set() for node_id in target_set}
        for edge in graph.get("edges", []):
            source, target = edge.get("from"), edge.get("to")
            if source in target_set and target in target_set:
                neighbors[source].add(target)
                neighbors[target].add(source)
        reached = {target_nodes[0]}
        pending = [target_nodes[0]]
        while pending:
            current = pending.pop()
            for neighbor in neighbors[current] - reached:
                reached.add(neighbor)
                pending.append(neighbor)
        if reached != target_set:
            errors.append("target_nodes must form one connected subgraph")
    if not isinstance(replacement, dict):
        errors.append("replacement must be a graph fragment object")
        replacement = {"nodes": [], "edges": []}
    fragment = {
        "schema": SCHEMA,
        "graph_id": f"{graph.get('graph_id', 'graph')}-replacement",
        "evidence": replacement.get("evidence", graph.get("evidence", [])),
        "nodes": replacement.get("nodes", []),
        "edges": replacement.get("edges", []),
    }
    errors.extend(f"replacement: {error}" for error in validate_graph(fragment, allow_external=True))
    if errors:
        raise ValueError('; '.join(errors))
    replacement_nodes = _node_index(fragment)
    survivors = set(original_nodes) - set(target_nodes)
    overlap = survivors & set(replacement_nodes)
    if overlap:
        errors.append("replacement node ids collide with surviving nodes: " + ", ".join(sorted(overlap)))
    def signatures(nodes):
        return sorted((''.join(node.get('relation', '').split()), tuple(sorted(node.get('assumptions', [])))) for node in nodes)

    if signatures(original_nodes[key] for key in target_nodes) == signatures(fragment['nodes']):
        errors.append('unchanged relations and assumptions: renaming is not a variation')
    if not spec.get("new_obligations"):
        errors.append("new_obligations must be non-empty")
    if not isinstance(spec.get("recovery_condition"), str) or not spec["recovery_condition"].strip():
        errors.append("recovery_condition must be a non-empty string")

    input_bindings = spec.get("input_bindings", [])
    output_bindings = spec.get("output_bindings", [])
    if not isinstance(input_bindings, list) or not isinstance(output_bindings, list):
        errors.append("input_bindings and output_bindings must be lists")
        input_bindings, output_bindings = [], []
    for binding in input_bindings:
        if not isinstance(binding, dict) or binding.get("old_to") not in target_nodes:
            errors.append("input binding must refer to a target old_to node")
        elif binding.get("new_to") not in replacement_nodes:
            errors.append("input binding must refer to a replacement new_to node")
    for binding in output_bindings:
        if not isinstance(binding, dict) or binding.get("old_from") not in target_nodes:
            errors.append("output binding must refer to a target old_from node")
        elif binding.get("new_from") not in replacement_nodes:
            errors.append("output binding must refer to a replacement new_from node")

    if errors:
        raise ValueError("; ".join(errors))

    reconnected, boundary_errors = _replace_edges(graph, set(target_nodes), input_bindings, output_bindings)
    errors.extend(boundary_errors)
    if errors:
        raise ValueError("; ".join(errors))

    result = copy.deepcopy(graph)
    result["graph_id"] = spec.get("graph_id", f"{graph['graph_id']}-replaced")
    result["nodes"] = [node for node in graph["nodes"] if node["id"] not in target_nodes] + fragment["nodes"]
    result["edges"] = reconnected + fragment["edges"]
    result["evidence"] = list(_evidence(graph, fragment).values())
    final_errors = validate_graph(result)
    if final_errors:
        raise ValueError("replacement result invalid: " + "; ".join(final_errors))
    return result


def compose_graph(left: dict[str, Any], right: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    errors = validate_graph(left) + validate_graph(right, allow_external=True)
    if errors:
        raise ValueError('; '.join(errors))
    left_nodes, right_nodes = _node_index(left), _node_index(right)
    overlap = set(left_nodes) & set(right_nodes)
    if overlap:
        errors.append("graphs have colliding node ids: " + ", ".join(sorted(overlap)))
    source = spec.get("source_output", {})
    target = spec.get("target_input", {})
    source_node, source_port_name = source.get("node"), source.get("port")
    target_node, target_port_name = target.get("node"), target.get("port")
    if source.get("graph") not in (None, left.get("graph_id")):
        errors.append("source_output.graph must identify the left graph")
    if target.get("graph") not in (None, right.get("graph_id")):
        errors.append("target_input.graph must identify the right graph")
    source_port = _find_port(left, source_node, source_port_name, "outputs")
    target_port = _find_port(right, target_node, target_port_name, "inputs")
    if source_port is None:
        errors.append("source output port does not exist")
    if target_port is None:
        errors.append("target input port does not exist")
    if source_port and target_port and (
        source_port.get("type") != target_port.get("type") or source_port.get("unit") != target_port.get("unit")
    ):
        errors.append("composition ports have incompatible type or unit")
    if not isinstance(spec.get("dependency_evidence"), str) or not spec["dependency_evidence"].strip():
        errors.append("dependency_evidence must be non-empty")
    if errors:
        raise ValueError("; ".join(errors))

    result = {
        "schema": SCHEMA,
        "graph_id": spec.get("graph_id", f"{left['graph_id']}+{right['graph_id']}"),
        "subject": left.get("subject", right.get("subject")),
        "evidence": list(_evidence(left, right).values()),
        "nodes": copy.deepcopy(left["nodes"] + right["nodes"]),
        "edges": copy.deepcopy(left["edges"] + right["edges"]),
    }
    _find_port(result, target_node, target_port_name, 'inputs').pop('external', None)
    result["edges"].append({
        "from": source_node,
        "to": target_node,
        "kind": "feeds",
        "from_port": source_port_name,
        "to_port": target_port_name,
        "evidence": [spec["dependency_evidence"]],
    })
    final_errors = validate_graph(result)
    if final_errors:
        raise ValueError("composition result invalid: " + "; ".join(final_errors))
    return result


def write_json(path: str | Path, value: dict[str, Any]) -> None:
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def command_validate(args: argparse.Namespace) -> None:
    graph = load_json(args.graph)
    errors = validate_graph(graph)
    print(json.dumps({"valid": not errors, "errors": errors}, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


def command_replace(args: argparse.Namespace) -> None:
    result = replace_subchain(load_json(args.graph), load_json(args.spec))
    write_json(args.output, result)
    print(json.dumps({"valid": True, "output": str(args.output), "graph_id": result["graph_id"]}, ensure_ascii=False))


def command_compose(args: argparse.Namespace) -> None:
    result = compose_graph(load_json(args.left), load_json(args.right), load_json(args.spec))
    write_json(args.output, result)
    print(json.dumps({"valid": True, "output": str(args.output), "graph_id": result["graph_id"]}, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate")
    validate_parser.add_argument("graph")
    validate_parser.set_defaults(func=command_validate)
    replace_parser = subparsers.add_parser("replace")
    replace_parser.add_argument("graph")
    replace_parser.add_argument("spec")
    replace_parser.add_argument("output")
    replace_parser.set_defaults(func=command_replace)
    compose_parser = subparsers.add_parser("compose")
    compose_parser.add_argument("left")
    compose_parser.add_argument("right")
    compose_parser.add_argument("spec")
    compose_parser.add_argument("output")
    compose_parser.set_defaults(func=command_compose)
    args = parser.parse_args()
    try:
        args.func(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
