"""Analysis and model SSP build steps."""

from __future__ import annotations

import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

from pycps_build import BuilderRegistry
from pyssp_standard import unpack_archive

from pyssp_workflow import fixture
from pyssp_workflow.analysis import read_analysis_descriptor
from pyssp_workflow.authoring._dirs import reset_dir
from pyssp_workflow.authoring._fmu import strip_model_exchange
from pyssp_workflow.authoring.derive import (
    DEFAULT_TIMEOUT_SECONDS,
    derive_analysis_from_sysml,
    derive_ssp_from_sysml,
)
from pyssp_workflow.authoring.graph import BuildArtifact, BuildResult, build_ssp


def build_analysis(
    architecture_dir: Path | str,
    analysis_dir: Path | str,
    composition: str,
    model_name: str,
    *,
    pyssp: str | Path | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    selections: Mapping[str, str] | None = None,
    core_definitions: bool = True,
    includes: Sequence[Path | str] = (),
) -> Path:
    """Reset ``analysis_dir`` and generate its SSV, SSM, and ``analysis.json``.

    ``architecture_dir`` is read-only. Returns ``analysis_dir``. ``selections``
    resolves SysML variation points in ``composition`` at build time only; the
    counterpart selection must reach :func:`build_model` so the SSV/SSM and the
    SSD agree. ``core_definitions`` reaches the ``pyssp`` CLI; it defaults to on
    because this ecosystem's architectures rely on ``pycps_sysml``'s packaged
    core definitions. ``includes`` reaches the CLI as repeated
    ``--architecture`` roots after the model root.
    """
    architecture = Path(architecture_dir)
    analysis = Path(analysis_dir)
    reset_dir(analysis)
    derive_analysis_from_sysml(
        architecture,
        analysis,
        composition,
        model_name=model_name,
        pyssp=pyssp,
        timeout=timeout,
        selections=selections,
        core_definitions=core_definitions,
        includes=includes,
    )
    return analysis


def unpack_ssp_archive(
    archive_path: Path | str,
    model_dir: Path | str,
) -> Path:
    """Reset ``model_dir`` and finalize the read-only SSP ``archive_path`` there.

    Nested FMUs are unpacked recursively and model-exchange metadata is stripped
    through the FMU facade. Returns ``model_dir``.
    """
    archive = Path(archive_path)
    model = Path(model_dir)
    reset_dir(model)
    unpack_archive(
        archive,
        model,
        recursive_fmus=True,
        overwrite=True,
    )
    strip_model_exchange(model)
    return model


def build_model(
    architecture_dir: Path | str,
    model_dir: Path | str,
    composition: str,
    *,
    fmu_root: Path | str | None = None,
    validate_fmus: bool = True,
    pyssp: str | Path | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    selections: Mapping[str, str] | None = None,
    configuration: str | None = None,
    producer_config: Mapping[str, str] | None = None,
    builder_options: Mapping[str, Mapping[str, object]] | None = None,
    core_definitions: bool = True,
    includes: Sequence[Path | str] = (),
    registry: BuilderRegistry | None = None,
) -> Path:
    """Export the model SSP into ``model_dir`` and unpack its FMUs.

    ``model_dir`` is an output and is reset after successful SSP derivation;
    ``architecture_dir`` and ``fmu_root`` are read-only. Model-exchange metadata
    is stripped from every unpacked FMU. Finalization is not atomic. Returns
    ``model_dir``. ``selections`` resolves SysML variation
    points in ``composition`` at build time only; the counterpart selection must
    reach :func:`build_analysis` so the SSD and the SSV/SSM agree. The archive
    provenance names ``configuration`` when one authored the selection.
    ``core_definitions`` reaches the ``pyssp`` CLI; it defaults to on because
    this ecosystem's architectures rely on ``pycps_sysml``'s packaged core
    definitions. ``includes`` reaches the CLI as repeated ``--architecture``
    roots after the model root. With ``registry=None`` this legacy derivation is
    unchanged and graph-only producer/builder options are rejected. A supplied
    registry opts into :func:`build_ssp` and forwards both option maps unchanged;
    graph execution always validates FMUs, so ``validate_fmus=False`` is rejected
    on that route.
    """
    architecture = Path(architecture_dir)
    model = Path(model_dir)
    fmu_base = Path(fmu_root) if fmu_root is not None else None
    if registry is None and (producer_config is not None or builder_options is not None):
        raise ValueError("producer/builder options require a graph-backed build")
    if registry is not None and not validate_fmus:
        raise ValueError("graph-backed model builds always validate FMUs")
    with tempfile.TemporaryDirectory(prefix=f"{model.name}_") as temp_dir:
        if registry is None:
            archive = Path(temp_dir) / "model.ssp"
            derive_ssp_from_sysml(
                architecture,
                archive,
                composition,
                fmu_root=fmu_base,
                validate_fmus=validate_fmus,
                pyssp=pyssp,
                timeout=timeout,
                selections=selections,
                configuration=configuration,
                core_definitions=core_definitions,
                includes=includes,
            )
        else:
            archive = build_ssp(
                architecture,
                Path(temp_dir) / "graph",
                composition,
                fmu_root=fmu_base,
                selections=selections,
                configuration=configuration,
                producer_config=producer_config,
                builder_options=builder_options,
                core_definitions=core_definitions,
                includes=includes,
                registry=registry,
            ).ssp
        unpack_ssp_archive(archive, model)
    return model


def _build_one(
    *,
    model_dir: Path | str,
    repo_root: Path | str,
    model_name: str | None = None,
    composition: str = "System",
    analysis: str,
    build_name: str = "model",
    artifacts_root: Path | str | None = None,
    validate_fmus: bool = True,
    pyssp: str | Path | None = None,
    selections: Mapping[str, Mapping[str, str]] | None = None,
    configurations: Mapping[str, str | None] | None = None,
    producer_config: Mapping[str, str] | None = None,
    builder_options: Mapping[str, Mapping[str, object]] | None = None,
    core_definitions: bool = True,
    includes: Sequence[Path | str] = (),
    registry: BuilderRegistry | None = None,
) -> fixture.BuiltFixture:
    """Build one analysis and its exported model SSP; packaging is not applied.

    ``selections`` is the fixture-wide map of analysis name to one selection
    map. That map reaches both :func:`build_analysis` and :func:`build_model`
    unchanged; the adapter resolves a key relative to the composition being
    generated (``path`` in the model, ``sut.path`` in the analysis). Selection
    is build-time only. ``configurations`` maps an analysis name to the SysML
    configuration that produced its selection; it reaches only the model build's
    provenance. ``includes`` reaches both derivations as repeated
    ``--architecture`` roots.
    """
    model = Path(model_dir)
    name = model_name or model.name
    artifacts = fixture.artifacts_root(repo_root, artifacts_root)
    architecture_dir = model / "architecture"
    analysis_dir = fixture.analysis_dir(artifacts, name, analysis)
    model_build_dir = fixture.model_dir(artifacts, name, analysis, build_name)
    scoped = (selections or {}).get(analysis)
    configuration = (configurations or {}).get(analysis)

    build_analysis(
        architecture_dir,
        analysis_dir,
        analysis,
        name,
        pyssp=pyssp,
        selections=scoped,
        core_definitions=core_definitions,
        includes=includes,
    )
    build_model(
        architecture_dir,
        model_build_dir,
        composition,
        fmu_root=repo_root,
        validate_fmus=validate_fmus,
        pyssp=pyssp,
        selections=scoped,
        configuration=configuration,
        producer_config=producer_config,
        builder_options=builder_options,
        core_definitions=core_definitions,
        includes=includes,
        registry=registry,
    )

    descriptor = read_analysis_descriptor(analysis_dir / "analysis.json")
    return fixture.BuiltFixture(
        model_name=name,
        analysis=analysis,
        analysis_dir=analysis_dir,
        model_dir=model_build_dir,
        descriptor=descriptor,
    )


def build_fixture(
    *,
    model_dir: Path | str,
    repo_root: Path | str,
    model_name: str | None = None,
    composition: str = "System",
    analyses: Sequence[str],
    build_name: str = "model",
    artifacts_root: Path | str | None = None,
    validate_fmus: bool = True,
    pyssp: str | Path | None = None,
    selections: Mapping[str, Mapping[str, str]] | None = None,
    configurations: Mapping[str, str | None] | None = None,
    producer_config: Mapping[str, str] | None = None,
    builder_options: Mapping[str, Mapping[str, object]] | None = None,
    core_definitions: bool = True,
    includes: Sequence[Path | str] = (),
    registry: BuilderRegistry | None = None,
) -> dict[str, fixture.BuiltFixture]:
    """Build one analysis and exported model SSP per analysis, keyed by analysis name.

    ``artifacts_root`` defaults to ``repo_root / "artifacts"``; it is never
    discovered from the working directory. Analysis artifacts land in
    ``<artifacts_root>/analyses/<model>/<analysis>`` and the model SSP in
    ``<artifacts_root>/models/<model>/<analysis>/<build_name>``. ``model_dir`` is
    the fixture directory and is read-only. Packaging is the caller's step.

    ``selections`` maps an analysis name to that analysis's selection map
    (``{"source": "stepImplementation"}``). The same map reaches both
    :func:`build_analysis` and :func:`build_model`; the adapter resolves a key
    relative to the composition being generated, so the caller does not build a
    second scope. ``configurations`` maps an analysis name to the SysML
    configuration that produced its selection, recorded as model SSP provenance;
    an entry with value ``None`` means the analysis composes the root.
    ``analyses`` remains the source of truth for which analyses exist; an
    unknown analysis name raises ``ValueError`` in either map. A missing map
    means that build runs on the analysis's authored selection. Selection is
    build-time only. ``core_definitions`` reaches both derivations; it defaults
    to on because this ecosystem's architectures rely on ``pycps_sysml``'s
    packaged core definitions. ``includes`` reaches both derivations as
    repeated ``--architecture`` roots after the model root. ``registry=None``
    preserves the legacy model route and rejects graph-only producer/builder
    options; a supplied registry opts every analysis's model build into graph
    execution and forwards the same two maps unchanged. Analysis generation stays
    unchanged.
    """
    if registry is None and (producer_config is not None or builder_options is not None):
        raise ValueError("producer/builder options require a graph-backed build")
    unknown = sorted(
        (set(selections or ()) | set(configurations or ())) - set(analyses)
    )
    if unknown:
        raise ValueError(
            "selections or configurations name analyses that are not built: "
            + ", ".join(unknown)
        )
    return {
        analysis: _build_one(
            model_dir=model_dir,
            repo_root=repo_root,
            model_name=model_name,
            composition=composition,
            analysis=analysis,
            build_name=build_name,
            artifacts_root=artifacts_root,
            validate_fmus=validate_fmus,
            pyssp=pyssp,
            selections=selections,
            configurations=configurations,
            producer_config=producer_config,
            builder_options=builder_options,
            core_definitions=core_definitions,
            includes=includes,
            registry=registry,
        )
        for analysis in analyses
    }


__all__ = [
    "BuildArtifact",
    "BuildResult",
    "build_fixture",
    "build_model",
    "build_analysis",
    "build_ssp",
    "unpack_ssp_archive",
]
