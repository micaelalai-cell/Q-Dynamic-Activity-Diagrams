# Q-Dynamic-Activity-Diagrams
Dynamic Activity Diagrams — Group Q, UML/SysML activity diagram layout, interactive editing and persistence.

## Dynamic Activity Diagram Editor

### Project Overview

Group Q - Task 1: Dynamic Activity Diagrams

An interactive activity diagram layout and editing system
with smart initial placement, swimlane optimization,
orthogonal edge routing, and persistent manual layouts.

### Features

- Smart initial node placement
- Swimlane arrangement and crossing reduction
- Fast, Balanced and Quality layout modes
- Interactive node dragging
- Swimlane reordering
- Edge waypoint and segment editing
- Creation of new nodes and edges
- JSON import and export
- Save and reopen diagrams without regenerating layouts

### Team Contributions

| Member | Responsibility |
|--------|----------------|
| P01 | Smart layout algorithms and layout API |
| P02 | Interactive SVG editor and Flask integration |
| P03 | Persistence, testing and system integration |

### Installation and Execution

Requirements: Python and Flask.
Verified with Python 3.14.10 and Flask 3.1.3.

```bash
python -m pip install -r requirements.txt
python server.py
```

Open http://127.0.0.1:8000/ in your browser.

### Automated Testing

```bash
python -m unittest discover -s tests -v
```

### Verification Results

- Layout tests: 6/6 passed
- Editor static tests: 4/4 passed
- Storage tests: 8/8 passed
- Integrated automated tests: 18/18 passed
- Human-reported browser acceptance checks: 14/14 passed

### Collaboration

The team used GitHub and groupctl for publishing,
synchronization, peer review, testing and integration.

### Known Limitations

- Layout optimization is heuristic and does not guarantee
  globally optimal crossing reduction.
- Nested swimlanes and pinned positions are not supported.
- Complete geometry validation and concurrent editing
  have not been fully verified.
- Windows reserved filename validation is incomplete.
- Browser acceptance was manual, not an exhaustive
  automated browser test suite.
- The Flask server is intended for local demonstration.

