---
id: CP-001
type: capability
title: Capabilities
summary: "Workflow capabilities: authoring, binding, simulate, compare, and node scheduling over standard artifacts."
date: 2026-12-22
status: current
---

# Capabilities

## Purpose

The workflow author choosing an execution route uses this capability to distinguish build, binding, simulation, comparison, and scheduling; without it, one step can silently acquire another step's responsibility.

---

Workflow users can build an SSP from a SysML architecture through the established
derivation route or the graph-backed route. A one-call Python build and a thin
build command expose the graph route. Fixture builders retain their legacy route
by default and use graph execution only when the caller supplies a registry.

| Step | User-visible outcome | Responsibility boundary |
| --- | --- | --- |
| Build | An SSP and retained build artifacts | Compose producers and own output order |
| Bind | A scenario applied to the built SSP | Keep binding explicit and separate |
| Simulate | A result produced by an external engine | Own no engine semantics |
| Compare | Measurements against a reference | Produce no acceptability verdict |
| Schedule | Optional timeouts, retries, and parallelism | Keep policy outside domain functions |

Analysis generation describes the scenario and experiment for each fixture.
Model generation creates the corresponding build. Scenario binding follows the
build; it is not a hidden side effect of either build route.

The graph route returns the root archive and a result record for every graph
receipt. Builders resolve selected and included FMU sources from metadata against
owned output and read-only fallback roots. Workflow does not stage FMUs or scan
metadata targets. Generated artifacts and the root stay beneath the output, while
external prebuilt artifacts retain read-only external paths. Builds do not cache,
execute graph nodes in parallel, or retry them.

The capability fails its boundary if a build computes a verdict, a comparison
runs an engine, or a domain function acquires scheduling policy. Public function
names and signatures belong to the module surface; dependency versions and
release limitations belong to distribution.
