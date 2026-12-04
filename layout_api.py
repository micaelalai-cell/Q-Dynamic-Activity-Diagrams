"""Provisional, GUI-independent Activity Diagram layout API (v0.1)."""
from copy import deepcopy
from math import isfinite
import json

from dummy_layout import optimize_with_dummies
from edge_router import check_routes
from metrics import measure_layout

MODES = {"fast": (1, 0), "balanced": (8, 2), "quality": (12, 4)}
BOX_KEYS = ("x", "y", "width", "height")
STATUSES = ("unlaid", "auto", "manual")


def _records(graph, key):
    records = graph.get(key)
    if not isinstance(records, list):
        raise ValueError(f"{key} must be a list")
    ids = set()
    for item in records:
        if not isinstance(item, dict):
            raise ValueError(f"{key} entries must be objects")
        ident = item.get("id")
        if not isinstance(ident, str) or not ident.strip():
            raise ValueError(f"{key} entries need a nonempty string id")
        if ident in ids:
            raise ValueError(f"Duplicate id in {key}: {ident}")
        ids.add(ident)
    return records, ids


def _size(item, name, default):
    value = item.get(name, default)
    if type(value) not in (int, float) or not isfinite(value) or value <= 0:
        raise ValueError(f"Node {item['id']}: {name} must be finite and positive")
    return value


def _point(p):
    return {"x": p[0], "y": p[1]}


def auto_layout(graph: dict, mode: str = "balanced", *, force: bool = False) -> dict:
    """Return a new JSON-compatible graph, without changing the input.

    Coordinates use global pixels, rectangle top-left origin.
    Edge sourcePort/targetPort are boundary points; waypoints exclude them.
    Existing geometry requires force=True. Laneless graphs use a private lane.
    """
    if not isinstance(graph, dict):
        raise ValueError("graph must be a JSON object")
    if not isinstance(mode, str) or mode not in MODES:
        raise ValueError("mode must be fast, balanced or quality")
    if type(force) is not bool:
        raise ValueError("force must be a boolean")
    try:
        json.dumps(graph, allow_nan=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("graph must be JSON-compatible with finite numbers") from exc
    nodes, node_ids = _records(graph, "nodes")
    edges, _ = _records(graph, "edges")
    lanes, lane_ids = _records(graph, "lanes")
    status = graph.get("layoutStatus", "unlaid")
    if status not in STATUSES:
        raise ValueError("layoutStatus must be unlaid, auto or manual")
    existing = (status != "unlaid"
                or any(item.get(k) is not None for item in nodes + lanes for k in ("x", "y"))
                or any(item.get("waypoints") or item.get("sourcePort") is not None
                       or item.get("targetPort") is not None for item in edges))
    if existing and not force:
        raise ValueError("Existing layout: load it unchanged, or explicitly use force=True")

    node_list = [n["id"] for n in nodes]
    lane_list = [l["id"] for l in lanes]
    private_lane = "__internal_unpartitioned__"
    if not lane_list:
        lane_list = [private_lane]
    membership = {}
    sizes = {}
    for n in nodes:
        ident = n["id"]
        lane = n.get("laneId")
        if lane_ids:
            if not isinstance(lane, str) or lane not in lane_ids:
                raise ValueError(f"Node {ident}: unknown or missing laneId")
        else:
            if lane is not None:
                raise ValueError(f"Node {ident}: laneId provided but no lanes exist")
            lane = private_lane
        membership[ident] = lane
        sizes[ident] = (_size(n, "width", 100), _size(n, "height", 40))
    links = []
    for e in edges:
        u, v = e.get("source"), e.get("target")
        if not isinstance(u, str) or not isinstance(v, str) or u not in node_ids or v not in node_ids:
            raise ValueError(f"Edge {e['id']}: invalid source or target")
        links.append((u, v))

    bb, db = MODES[mode]
    _, _, best, info = optimize_with_dummies(
        node_list, links, lane_list, membership,
        balanced_budget=bb, dummy_budget=db, node_sizes=sizes)
    boxes, lane_boxes, routes = best["nodes"], best["lanes"], best["routes"]
    if set(boxes) != node_ids or best["edges"] != links or set(lane_boxes) != set(lane_list):
        raise RuntimeError("Layout engine changed the graph")
    if len(routes) != len(links):
        raise RuntimeError("Layout engine lost an edge")
    # Explicit checks for critical output invariants (not disabled by python -O).
    for ident, b in boxes.items():
        l = lane_boxes[membership[ident]]
        if not (all(isfinite(b[k]) for k in BOX_KEYS)
                and b["width"] == sizes[ident][0] and b["height"] == sizes[ident][1]
                and l["x"] <= b["x"] and b["x"]+b["width"] <= l["x"]+l["width"]+1e-7
                and l["y"]+36 <= b["y"] and b["y"]+b["height"] <= l["y"]+l["height"]+1e-7):
            raise RuntimeError(f"Invalid geometry for node {ident}")
    check_routes(boxes, links, routes)
    metrics = measure_layout(boxes, routes)
    if metrics["node_overlaps"] or metrics["node_penetrations"]:
        raise RuntimeError("Invalid layout: overlapping nodes or penetrations")
    if any(not isfinite(v) for route in routes for pt in route for v in pt):
        raise RuntimeError("Invalid route coordinates")

    result = deepcopy(graph)
    for n in result["nodes"]:
        n.update(boxes[n["id"]])
    # The output array is ordered left-to-right, but lane membership stays unchanged.
    by_id = {l["id"]: l for l in result["lanes"]}
    result["lanes"] = []
    for i, lane in enumerate(best["lane_order"]):
        if lane not in by_id:
            continue
        item = by_id[lane]
        item.update(lane_boxes[lane], order=i)
        result["lanes"].append(item)
    back = set(best["back"])
    for edge, pair, route in zip(result["edges"], links, routes):
        edge.update(sourcePort=_point(route[0]), targetPort=_point(route[-1]),
                    waypoints=[_point(pt) for pt in route[1:-1]], isBackEdge=pair in back)

    # Canvas includes any routed line outside the swimlane rectangle.
    all_boxes = list(boxes.values()) + list(lane_boxes.values())
    width = max([0] + [b["x"]+b["width"] for b in all_boxes] + [x for r in routes for x,y in r]) + 20
    height = max([0] + [b["y"]+b["height"] for b in all_boxes] + [y for r in routes for x,y in r]) + 20
    result.update(layoutStatus="auto", layoutMetrics=metrics,
                  layoutInfo={"apiVersion": "0.1", "algorithm": "swimlane-layered-dummy",
                              "mode": mode, "canvas": {"width": width, "height": height},
                              "candidateInfo": info})
    return result
