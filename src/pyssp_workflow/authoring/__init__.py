"""Authoring: SysML derivation, fixture builds, and explicit builder composition.

This module owns command and build composition only. SysML derivations invoke
``pyssp_sysml`` and ``omc`` as subprocesses and exchange SysML, SSP, SSV, SSM,
and FMU artifacts with ``pyssp_standard``. The builder registry factory imports
public builders from ``pyfmi_sysml`` and ``pyssp_sysml.builder`` and registers
fresh instances explicitly, without entry-point discovery. No authoring module
imports ``pyssp_vv``.

The build steps reset their output directory and leave their inputs untouched:
``architecture_dir`` and the legacy ``source_dir`` are read-only.
"""

from pyssp_workflow.authoring.build import (
    BuildArtifact,
    BuildResult,
    build_analysis,
    build_fixture,
    build_model,
    build_ssp,
    unpack_ssp_archive,
)
from pyssp_workflow.authoring.derive import (
    DEFAULT_TIMEOUT_SECONDS,
    derive_analysis_from_sysml,
    derive_ssd_from_sysml,
    derive_ssp_from_sysml,
)
from pyssp_workflow.authoring.fmu import build_fmu_from_modelica
from pyssp_workflow.authoring.legacy import build_legacy_fixture, build_legacy_model
from pyssp_workflow.authoring.registry import create_builder_registry
from pyssp_workflow.authoring.report import report_builds

__all__ = [
    "BuildArtifact",
    "BuildResult",
    "DEFAULT_TIMEOUT_SECONDS",
    "build_fixture",
    "build_fmu_from_modelica",
    "build_legacy_fixture",
    "build_legacy_model",
    "build_model",
    "build_analysis",
    "build_ssp",
    "create_builder_registry",
    "derive_ssd_from_sysml",
    "derive_ssp_from_sysml",
    "derive_analysis_from_sysml",
    "report_builds",
    "unpack_ssp_archive",
]
