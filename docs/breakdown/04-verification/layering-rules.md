---
id: TEST-001
type: test
title: Layering rules
summary: "AST import-graph tests that keep the package a composition layer and confine judgment to the node layer."
date: 2026-12-22
status: current
---

# Layering rules

## Purpose

The verifier reviewing a new module uses this check contract to understand the executable boundary tests; without it, an import that bypasses composition rules can look indistinguishable from an allowed dependency.

---

`tests/test_layering.py:1-140` parses every source module with `ast` and implements the
boundaries owned by (Architecture) `INFO-002`; this leaf owns the checks rather
than a second statement of the architecture.

The internal dependency table declares `fixture` to `analysis`, `authoring` and
`binding` to `fixture` and `analysis`, `cli` to `authoring`, and `nodes` to all
domain layers. Empty sets remain explicit for `analysis` and `compare`
(`tests/test_layering.py:17-25`). The test walks real files, resolves relative
imports against their packages, and recognizes literal dynamic imports
(`tests/test_layering.py:42-140`).

The executable checks reject:

- Undeclared layers and imports outside the internal dependency table.
- Flow-engine imports outside `nodes` and judgment imports outside `nodes`.
- Any `pyssp_vv` import in `authoring` and non-measurement or non-evidence V&V
  imports in `compare`.
- Measurement or judgment capability markers in workflow source.
- `pyssp_standard` submodule imports and direct raw SSD version/system access.

Synthetic-module probes prove that relative imports cannot bypass the layer table,
dynamic judgment imports fail, and dunder imports cannot smuggle the flow engine
(`tests/test_layering.py:296-361`). The graph adapter calls public
`pyfmi_sysml.load_architecture`; no direct dialect-loader import is needed, and
private upstream modules remain prohibited.

The final full workflow run includes these static checks. Their presence does not
establish released-wheel compatibility, build behavior, or absence of the two
unrelated full-suite failures. A new internal module without a table entry is a
hard architecture failure, not a test-only omission.
