# Layout API draft v0.1 (not team-approved)

Run from the root of the Q-Dynamic-Activity-Diagrams repository.
Python 3.10+, standard library only.

## Entry point

```python
from layout_api import auto_layout
result = auto_layout(graph, mode="balanced")
```

Input: a JSON object with `nodes`, `edges`, `lanes` arrays. Each record has a unique,
nonempty string `id` within its array. Each edge has `source`, `target` node IDs.
Each node has `laneId` referring to a lane ID; if lanes is empty, omit laneId or use null.
Optional positive finite `width`, `height` default to 100, 40. Nodes may carry type,
label and additional JSON metadata. Other input fields are deep-copied, except layout-owned fields.
`layoutStatus` may be absent or `unlaid`; `auto` or `manual` signals existing layout.
Existing coordinates, ports, or nonempty waypoints also trigger the guard.
The API raises ValueError rather than overwriting layout, unless caller explicitly sets `force=True`.
Do not call the API when loading saved documents.

Output: same IDs, node array order and edge array order, lane membership and graph connectivity.
Node and lane `x`, `y`, `width`, `height` are global rectangle coordinates in pixels
(origin top-left; X right, Y down). `lanes` array is sorted left-to-right and `order` is zero-based.
Edges have `sourcePort` and `targetPort` as absolute `{x,y}` points on node boundaries,
`waypoints` as the intermediate points only, and `isBackEdge` as a layout classification
(not a UML semantic judgment). Draw a polyline from sourcePort via waypoints to targetPort.
Multiple edges with same endpoints remain separate by ID and input index.
`layoutMetrics` describes the result; `layoutInfo.canvas` covers both boxes and paths.
`layoutStatus` becomes `auto`. The editor should set `manual` after editing and
must invalidate stale layout metrics or recompute them; save/load remains outside this API.

Modes: fast (1 balanced candidate, no dummy candidates), balanced (8,2),
quality (12,4). These are candidate budgets, not time guarantees.
Quality search does not guarantee global optimality, and crossing counts can remain nonzero.
A laneless graph uses a private lane internally and exposes no extra lane; there is residual padding.
Nested/multi-dimensional lanes, mixed assigned/unassigned nodes in a partitioned diagram,
fixed lane order, pinned positions, and automatic reconciliation after semantic edits are not supported.
Use normal Python execution (not -O); legacy internals use assertions for some geometry checks.

## Test and demo

```
python -m unittest discover -s tests -v
python demo_layout_api.py
python dummy_test.py --case larger_graph --output api_regression_results
```

The test module uses the existing stress_test.py fixtures and checks ten graphs plus
variable-size nodes, input validation, no mutation, geometry, roundtrip JSON, deterministic
small examples, all modes, empty/laneless graphs, and saved-layout protection.
The demo writes api_layout_result.json, without altering api_example.json.
The schema, mode budgets, and API names are provisional until Q group approves them.
