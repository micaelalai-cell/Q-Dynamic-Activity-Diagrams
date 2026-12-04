"""Proposed JSON persistence layer for the Q group Activity Diagram editor.

This is an independent integration prototype, not an approved team API.
"""
import json
import math
import os
import re
import tempfile
from pathlib import Path

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_STATUSES = {"unlaid", "auto", "manual"}


def _ids(records, name):
    if not isinstance(records, list):
        raise ValueError(f"{name} must be an array")
    ids = []
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"]:
            raise ValueError(f"each {name} entry must have a nonempty string id")
        ids.append(record["id"])
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate IDs in {name}")
    return set(ids)


def _point(p, field):
    if not isinstance(p, dict):
        raise ValueError(f"{field} must be a point object")
    for key in ("x", "y"):
        v = p.get(key)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            raise ValueError(f"{field}.{key} must be finite number")


def validate_diagram(diagram):
    """Check core graph integrity and basic layout fields; preserve extra metadata."""
    if not isinstance(diagram, dict):
        raise ValueError("diagram must be an object")
    diagram_id = diagram.get("diagramId")
    if not isinstance(diagram_id, str) or not _ID.fullmatch(diagram_id):
        raise ValueError("diagramId must be a safe nonempty ID (letters, digits, . _ -)")
    status = diagram.get("layoutStatus", "unlaid")
    if status not in _STATUSES:
        raise ValueError("invalid layoutStatus")
    lanes = diagram.get("lanes")
    nodes = diagram.get("nodes")
    edges = diagram.get("edges")
    lane_ids = _ids(lanes, "lanes")
    node_ids = _ids(nodes, "nodes")
    _ids(edges, "edges")
    for n in nodes:
        lane_id = n.get("laneId")
        if lane_id is not None and lane_id not in lane_ids:
            raise ValueError(f"unknown laneId: {lane_id}")
        if lanes and lane_id is None:
            raise ValueError(f"node {n['id']} missing laneId")
        for field in ("x", "y", "width", "height"):
            if field in n:
                value = n[field]
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                    raise ValueError(f"invalid node {n['id']} {field}")
                if field in ("width", "height") and value <= 0:
                    raise ValueError(f"node {n['id']} {field} must be positive")
    for edge in edges:
        if edge.get("source") not in node_ids or edge.get("target") not in node_ids:
            raise ValueError(f"edge {edge['id']} references nonexistent node")
        for port in ("sourcePort", "targetPort"):
            if port in edge:
                _point(edge[port], port)
        if "waypoints" in edge:
            if not isinstance(edge["waypoints"], list):
                raise ValueError("waypoints must be array")
            for p in edge["waypoints"]:
                _point(p, "waypoint")
    for lane in lanes:
        if "order" in lane and (isinstance(lane["order"], bool) or not isinstance(lane["order"], int) or lane["order"] < 0):
            raise ValueError("lane order must be nonnegative integer")
    # JSON strictness ensures that no NaN/Infinity or arbitrary Python objects can be saved.
    try:
        json.dumps(diagram, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as e:
        raise ValueError("diagram contains values unsupported by strict JSON") from e
    return diagram


def save_diagram(diagram, directory="saved_diagrams"):
    """Atomically save a complete diagram as UTF-8 JSON; return its file path."""
    validate_diagram(diagram)
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    destination = root / (diagram["diagramId"] + ".json")
    payload = json.dumps(diagram, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=root, prefix=".tmp-", suffix=".json", delete=False) as f:
            temp_path = Path(f.name)
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, destination)
        return destination
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def load_diagram(diagram_id, directory="saved_diagrams"):
    """Load exactly the saved layout without invoking auto_layout; return None if absent."""
    if not isinstance(diagram_id, str) or not _ID.fullmatch(diagram_id):
        raise ValueError("invalid diagram ID")
    source = Path(directory) / (diagram_id + ".json")
    if not source.exists():
        return None
    with source.open("r", encoding="utf-8") as f:
        def reject_constant(s):
            raise ValueError(f"invalid JSON constant: {s}")
        data = json.load(f, parse_constant=reject_constant)
    validate_diagram(data)
    if data["diagramId"] != diagram_id:
        raise ValueError("filename and diagramId differ")
    return data
