---
id: CP-003
type: capability
title: Distribution
summary: "Package identity, base dependencies, the dev extra, and installation of capabilities from their release assets."
date: 2026-12-22
status: current
---

# Distribution

## Purpose

The packager assessing an installable workflow uses this distribution contract to identify dependencies and release readiness; without it, editable graph evidence can be mistaken for compatible released wheels.

---

Package metadata identifies pyssp-workflow 0.4.1 as pre-alpha, MIT-licensed, and
requiring Python 3.11 or later. The current working tree declares a console entry
point and only the development extra; every directly owned capability pin remains
a base dependency.

| Distribution | Pinned release | Role in the current tree |
| --- | --- | --- |
| experimental-pyssp-standard | 0.9.4.dev0 | SSP and scenario artifacts |
| pycps-build | 0.2.0 | Graph, runner, and registries |
| pyfmi-sysml | 0.3.0 | Selected architecture loader and builders |
| pyssp-simulate | 0.4.0 | Simulation composition |
| pyssp-vv | 0.3.0 | Measurement, evidence, and judgment |
| sequence-extensions-flow | 3.2.0 | Optional node scheduling |
| pyssp-sysml | 0.7.0 | SysML CLI and SSP builder |
| pyfmi-interfaces | 0.7.0 | Install-only FMI support |

The dialect pycps-sysml is transitive again: the SysML siblings own its pin, and
workflow calls the public pyfmi-sysml loader rather than importing the dialect
loader directly. Only pyfmi-interfaces remains install-only. The development
extra contains pytest and ruff, and the console metadata names pyssp-workflow.

Editable sibling checkouts currently provide the public APIs used by the verified
graph implementation. Released-wheel compatibility remains open for pycps-build,
pyfmi-sysml, and pyssp-sysml: their pinned assets are incompatible or unverified
against this working tree, and no clean wheel install, network release check, or
new workflow release has occurred. Current dependency pins must not be presented
as proof that the graph API or CLI works from released wheels.

A release is ready only when compatible sibling release assets exist and a clean
install repeats the API, CLI, and real-fixture verification. Until then, the
honest distribution state is editable implementation evidence plus an open
released-wheel gate.
