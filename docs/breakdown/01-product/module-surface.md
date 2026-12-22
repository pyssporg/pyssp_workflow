---
id: INFO-005
type: info
title: Module surface
summary: "Public module surfaces, the bind signature and its four placements, and the plain records they return."
date: 2026-12-22
status: current
---

# Module surface

## Purpose

The caller selecting a public workflow surface uses this contract to choose functions and interpret returned values; without it, upstream execution objects and workflow-owned results can be confused.

---

Seven modules form the public surface. Paths and frozen workflow records cross these borders; upstream execution objects do not.

| Module | Public responsibility |
| --- | --- |
| `authoring` | Graph and legacy builds, derivation, registries, and reporting |
| `binding` | `bind` and `BindingResult` for four scenario placements |
| `cli` | Thin `build` delegation to `authoring.build_ssp` |
| `compare` | Comparison requests, records, and `compare_csvs` |
| `analysis` | Experiment, descriptor, and scenario artifacts |
| `fixture` | `BuiltFixture` and explicit artifact path helpers |
| `nodes` | Optional derivation and evidence scheduling wrappers |

```text
build_ssp(architecture_dir, output_dir, composition, *, fmu_root=None,
          selections=None, configuration=None, producer_config=None,
          builder_options=None, core_definitions=True, includes=(),
          registry=None) -> BuildResult
```

`BuildResult` and `BuildArtifact` are frozen records for the root SSP and graph-ordered receipts.
Each artifact names its node, builder, kind, and path (`src/pyssp_workflow/authoring/graph.py:24-39`).
The public FMI loader resolves selections once with configuration retained as provenance; graph and
context share that selected architecture (`src/pyssp_workflow/authoring/graph.py:123-150`). An omitted
registry creates the standard registry, while a supplied registry reaches the runner unchanged.

Workflow checks bidirectional input overlap and validates result paths before resetting output.
Generated receipts and the root publish beneath `output_dir`; external prebuilt receipts retain
read-only external paths (`src/pyssp_workflow/authoring/graph.py:95-112`). No workflow metadata
staging or target scanning remains.

`build_model` and `build_fixture` forward producer and builder option maps unchanged on the opt-in
graph route, then use `unpack_ssp_archive`; legacy routing rejects graph-only options
(`src/pyssp_workflow/authoring/build.py:85-158`). `create_builder_registry` returns fresh standard
builders and caller addons without discovery. Archive finalization recursively unpacks SSP and FMUs,
strips model-exchange metadata, and returns the model path (`src/pyssp_workflow/authoring/build.py:63-82`).

`bind(build, ssv, *, set_name=None, mode="external"|"inline", ssm=None,
mapping="attach"|"flatten", components=None) -> BindingResult` supports external
or inline placement with attached or flattened mapping. It returns the SSP,
placement, parameter set, resources, components, and parameter count while
leaving scenario inputs read-only (`src/pyssp_workflow/binding.py:22-49`).
