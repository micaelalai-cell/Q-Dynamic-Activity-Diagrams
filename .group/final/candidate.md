# Group Final Report

## Assignment
# Task 1 — Group Q: Dynamic Activity Diagrams

## Objective

Develop a dynamic activity diagram layout and editing tool as part of the larger Process Algebra and UML/SysML modeling project.

## Primary Focus

Smart Initial Placement is the primary technical focus of this assignment.

The system should automatically produce a readable initial arrangement of nodes, edges, and swimlanes while attempting to minimize edge crossings.

## Functional Requirements

1. Automatically calculate initial node positions.
2. Arrange and align swimlanes.
3. Reduce unnecessary edge crossings.
4. Allow users to move nodes.
5. Allow users to reorder swimlanes.
6. Allow users to adjust arrow paths and segments.
7. Allow users to create new nodes and edges.
8. Save the complete diagram and its layout.
9. Restore saved diagrams without automatically regenerating their layout.

## Scope

Simple rectangular nodes and ordinary directed arrows are sufficient.

Specialized UML symbols, decorative rendering, different edge styles, and complete Process Algebra parsing are outside the required scope of this group.

## Proposed Division of Labor

- P01: Smart layout algorithms and layout API.
- P02: Interactive activity diagram editor.
- P03: Persistence, testing, and system integration.

## Collaboration

The group will use GitHub and groupctl to publish, review, integrate, and test contributions.

Each member will collaborate with their own AI assistant. Reviews, tests, integration decisions, and approvals must reflect actual work and verification.

## Submission

Submit Task1Q.txt containing the GitHub URL of the group's code base.

## Result
Group Q successfully implemented and integrated a dynamic activity diagram editor with smart layout, interactive editing and persistent manual layouts.

## Canonical Commit
bd066a490ec43ddff17d72ae139cb7b9d7d2e1c4

## Important Changes
- C-P01-80596cb052: Implement smart initial activity diagram layout engine with unified Python API, swimlane optimization, orthogonal routing, dummy nodes, performance optimization and automated tests. (P01)
- C-P03-b0831f46c0: Implement JSON persistence, atomic saving, layout restoration, graph validation and automated storage tests. (P03)
- C-P02-0b68097f45: Implement interactive SVG activity diagram editor with node dragging, swimlane editing, edge adjustment, diagram creation and Flask integration. (P02)

## Validation
Automated checks passed. Evidence: E-20261204T060956Z-P03-6bd9cbad5e.
- ["C:\\Users\\micae\\AppData\\Local\\pipx\\pipx\\venvs\\groupctl\\Scripts\\python.exe", "-m", "unittest", "discover", "-s", "tests", "-v"]
- Review E-20261204T045627Z-P03-89ffb0e179: accept — Reviewed the published layout API and its compatibility with the storage module. Accept within the documented scope.
- Review E-20261204T050930Z-P03-07e1ca7eaa: accept — Reviewed editor source and verified compatibility with layout and storage modules through integrated automated tests and manual browser acceptance checks.
- Review E-20261204T051314Z-P01-5af240ade8: accept — Reviewed storage implementation and tests. Accept within the documented assignment scope, with known filename, geometry validation and concurrency limitations.
- Human evidence: P03 reported all 14 browser acceptance checks passed on integrated commit 65569a7497a5f00d4bcffe5ef2c24f1d69a940e7.

## Known Limitations
Heuristic layout does not guarantee globally optimal crossing reduction.
Nested swimlanes, pinned positions and concurrent editing are not fully supported.
Geometry and Windows reserved filename validation remain incomplete.

## Unincorporated Changes

## Contributors
- P01
- P02
- P03
