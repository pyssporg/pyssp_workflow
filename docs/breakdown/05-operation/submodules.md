---
id: INFO-004
type: info
title: Install model
summary: Capabilities installed from release assets; cross-repo development in a flat ecosystem checkout.
date: 2026-12-22
status: current
---

# Install model

## Purpose

The developer preparing a workflow environment uses this install model to choose release or editable dependencies; without it, a flat workspace's working graph APIs can be mistaken for a verified release installation.

---

The package does not vendor capability submodules. Its base dependencies are PEP
508 direct references to sibling release assets, and a normal editable install of
this repository resolves those assets (`pyproject.toml:28-44`). Only
`pyfmi-interfaces` is install-only.

| Distribution | Current composition role |
| --- | --- |
| `experimental-pyssp-standard` | SSP and scenario artifacts |
| `pycps-build` | Graph, runner, context, and registry |
| `pycps-sysml` | Transitive dialect owned by SysML siblings |
| `pyfmi-sysml` | Selected architecture loader and FMI builders |
| `pyssp-sysml` | SysML CLI and metadata-led SSP builder |
| `pyssp-simulate` | Simulation composition |
| `pyssp-vv` | Comparison, evidence, and node judgment |
| `sequence-extensions-flow` | Optional node scheduling |
| `pyfmi-interfaces` | Install-only FMI bundle support |

The experimental standard checkout supplies the `pyssp_standard` import package;
its release asset comes from the fork's alpha branch. Workflow uses
`pyfmi_sysml.load_architecture`, so the dialect is transitive again and its pin
has one owner rather than a second direct reference here.

For cross-repository graph development, use the flat ecosystem checkout and
install each sibling working tree editable into one interpreter. This environment
supports selected loading, generic publication roots, metadata-led SSP assembly,
and real consumer acceptance. Do not add vendored submodules or unreleased URLs.

The released-wheel route remains a separate gate. Current pycps-build,
pyfmi-sysml, and pyssp-sysml assets are incompatible or unverified for this working
tree, and no clean wheel install has occurred. A normal editable install from
release assets therefore must not be offered as proof of the new build route.

After compatible sibling releases exist, update their direct references through
the normal release process and repeat API, CLI, and real-fixture checks in a clean
wheel environment. Until that evidence exists, use the flat editable workspace
for graph development and retain the release limitation in every status claim.
