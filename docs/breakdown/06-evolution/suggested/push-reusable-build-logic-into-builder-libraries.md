---
id: IMP-002
type: imp
title: Push reusable build logic into builder libraries
summary: Reusable producer helpers need ownership and regression evidence before workflow duplication can be removed.
date: 2026-12-22
status: suggested
---

# Push reusable build logic into builder libraries

## Purpose

The maintainer selecting build improvements uses this work item to decide which producer behavior has a reusable owner; without it, workflow logic could move without an owning API or regression evidence.

---

Inspect each evidenced helper and reuse existing public builder APIs before proposing new ones. Move behavior only when ownership and reuse value are clear; otherwise retain it in workflow. This candidate proposes no relocation by itself.

- Problem: Producer helpers inside workflow can hide reusable behavior and preserve duplication across build routes. Workflow must retain composition rather than absorb or redistribute capabilities without an owner (Intent) `INFO-001`.

| Source | Evidence |
| --- | --- |
| `src/pyssp_workflow/authoring/derive.py:13-65` | Assembles shared SysML CLI arguments. |
| `src/pyssp_workflow/authoring/derive.py:68-220` | Wraps SSD, SSP, and analysis generation. |
| `src/pyssp_workflow/authoring/fmu.py:18-159` | Writes OMC scripts, compiles, and finalizes FMUs. |
| `src/pyssp_workflow/authoring/build.py:63-82` | Unpacks and mutates archives for builds. |
| `src/pyssp_workflow/authoring/_fmu.py:10-22` | Unpacks and mutates archives for builds. |

- Rationale: `pyssp_sysml` exposes `generate_ssp`, `generate_ssd`, and `generate_analysis`, but they are not established drop-in replacements for all workflow options. The OMC producer owner is unresolved. Archive helpers need individual ownership review, not presumed `pyssp_sysml` ownership.
- Lessons: Workflow retains graph execution, publication, fixture sequencing, ordering, explicit paths, and retry policy. Graph-backed build delivery and specific moves covered by (First-class graph-backed SSP builds) `IMP-001` stay outside this candidate. Similar FMU production elsewhere does not establish ownership.
- Acceptance: Every evidenced helper is inspected. Each actual move reuses an existing public builder API or follows a clear ownership decision. Superseded workflow duplication is deleted. Ordering, explicit paths, publication, and retry policy remain in workflow. Behavior and public workflow boundaries remain unchanged, and owner-side plus workflow regression verification passes for each move.
- Dependencies: Selection needs API option-parity findings, ownership decisions, and regression evidence. Next event: maintainers hold a selection and ownership-review event without setting implementation order. No active plan exists.
