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