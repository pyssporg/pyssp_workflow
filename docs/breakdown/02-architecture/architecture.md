---
id: INFO-002
type: info
title: Architecture
summary: Module boundaries, dependency rules, library border rule, and node contract for the composition layer.
date: 2026-12-22
status: current
---

# Architecture

## Purpose

The maintainer changing workflow composition uses this architecture to place execution and data ownership; without it, producer internals, scheduling, or judgment can cross into the wrong module.

---

The package composes public capabilities over standard artifacts, as required by (Intent) `INFO-001`.
It owns work order, explicit paths, and retained outputs, not producer semantics. Internal dependencies remain acyclic.

| Layer | Permitted internal imports |
| --- | --- |
| `fixture` | `analysis` |
| `analysis` | None |
| `authoring` | `fixture`, `analysis` |
| `binding` | `fixture`, `analysis` |
| `compare` | None |
| `cli` | `authoring` |
| `nodes` | All domain layers and `sequence_extensions` |

`pyfmi_sysml.load_architecture` performs one selected load with configuration kept as provenance.
FMI builders own selected architecture and metadata-relative targets beneath `output_dir`
(`../pyfmi_sysml/src/pyfmi_sysml/parse.py:128-180`). Workflow calls that public loader and does not
import the dialect loader or scan metadata targets.

`pyssp_sysml` resolves SSP resources from metadata against primary `output_dir` and read-only
fallback roots, including include-only definitions with no graph node. `SspBuilder` forwards the
selected architecture without re-resolving it and never reads `context.outputs` or FMU receipts
for assembly (`../pyssp_sysml/src/pyssp_sysml/builder.py:36-55`).

Generic `BuildContext.publication_root` names the orchestrator's final destination, distinct from
the temporary execution directory (`../pycps_build/src/pycps_build/contract.py:39-61`). The SSP
builder forwards it to metadata-source guards that reject absolute, fallback, and include-only
sources overlapping publication. Workflow sets the field, checks generic overlap and result paths,
then publishes only after validation (`src/pyssp_workflow/authoring/graph.py:138-202`). Generated
artifacts stay beneath output; external prebuilt result paths remain read-only external paths.

Registry exceptions stay narrow: the factory accepts addons and returns a registry; optional
registries on the three build functions accept that public type (`AGENTS.md:56-62`). Upstream
execution objects do not cross. Custom instances pass through without discovery, caching,
parallelism, or retries. Opt-in model and fixture routing share existing archive finalization.

The CLI depends only on `authoring`; binding remains separate. `authoring` never imports
`pyssp_vv`, only `nodes` may import `pyssp_vv.judge`, and comparison cannot reach judgment
(`tests/test_layering.py:17-36`). Nodes retain explicit paths, one output, picklable values, and
child-process engine execution. These boundaries keep producer semantics out of orchestration.
