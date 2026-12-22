"""Explicit builder composition for authoring workflows."""

from __future__ import annotations

from collections.abc import Iterable

from pycps_build import Builder, BuilderRegistry
from pyfmi_sysml import (
    CsvBuilder,
    FmuBuilder,
    InteropBuilder,
    MeToCsBuilder,
    RprBuilder,
    ScenarioBuilder,
)
from pyssp_sysml.builder import SspBuilder


def create_builder_registry(*, addons: Iterable[Builder] = ()) -> BuilderRegistry:
    """Return a fresh registry with explicit standard builders and ``addons``.

    Standard builder instances are created on every call and registered in this
    order: FMU, interoperability, RPR, CSV, scenario, ME-to-CS, and SSP. Addon
    instances are registered afterwards as supplied. Duplicate identifiers
    propagate ``BuilderRegistry`` errors. No entry-point discovery is used.
    """
    registry = BuilderRegistry()
    for builder in (
        FmuBuilder(),
        InteropBuilder(),
        RprBuilder(),
        CsvBuilder(),
        ScenarioBuilder(),
        MeToCsBuilder(),
        SspBuilder(),
    ):
        registry.register(builder)
    for builder in addons:
        registry.register(builder)
    return registry


__all__ = ["create_builder_registry"]
