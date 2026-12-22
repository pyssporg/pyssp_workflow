---
id: IMP-001
type: imp
title: First-class graph-backed SSP builds
summary: Corrected builder-led builds and real acceptance are verified; only released-wheel verification remains.
date: 2026-12-22
status: selected
---

# First-class graph-backed SSP builds

## Purpose

The implementer finishing first-class builds uses this work item to preserve the corrected ownership and release gate; without it, editable evidence or old receipt-driven claims could be mistaken for completion.

---

Build composition previously lacked a graph-backed `build_ssp` and build command.
The implemented slice now uses builder-owned metadata for targets and SSP
resources, thin workflow graph execution and publication, and existing archive
finalization (Architecture) `INFO-002`. Binding remains separate and legacy
fixture routing remains the default.

- Evidence: corrected editable checks passed 363 `pyfmi_sysml` tests with 9
  skipped and 4 deselected, 463 `pyssp_sysml` tests, 21 `pycps_build` tests, and
  20 real reference graph tests. Workflow passed 133 tests with only the same two
  pre-existing bundle and nodes failures. Ruff passed in every changed repository
  (Module test coverage) `TEST-003`.
- Lessons: metadata, not receipts, drives assembly. Selected loading and producer
  targets belong to `pyfmi_sysml`; primary/fallback resource resolution belongs
  to `pyssp_sysml`; workflow owns no metadata staging or target scanning.
  `BuildContext.publication_root` is the generic guard against deleting absolute,
  fallback, or include-only sources during publication.
- Verified findings: `..` escapes and unresolved selections are closed by FMI
  loading/targets; overlap, pre-reset validation, and option forwarding are closed
  by workflow; include-only prebuilt resolution is closed by the SSP builder.
  Real typed Step/Sine, body oneStage/twoStages, GainOffset, CSV, CLI, and opt-in
  fixture cases prove the corrected contracts.
- Result boundary: generated artifacts and the root publish beneath output;
  external prebuilt receipts may remain read-only external paths. Receipts remain
  result records and are never assembly inputs.
- Release dependency: `pycps-build`, `pyfmi-sysml`, and `pyssp-sysml` release
  assets remain incompatible or unverified. No clean wheel install or network
  release check occurred, so editable evidence cannot close this gate.
- Acceptance: overall done requires compatible released dependencies and a clean
  install repeating API, CLI, and real-fixture verification. Custom registries,
  binding separation, legacy defaults, and exclusions remain unchanged.
- Dependencies: the remaining work needs only compatible released wheels and
  clean-install evidence; the two unrelated baseline failures stay separate.
