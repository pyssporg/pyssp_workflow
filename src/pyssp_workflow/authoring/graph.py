"""One-call SSP builds composed through the public ``pycps_build`` graph."""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pycps_build import (
    ArtifactReceipt,
    BuildContext,
    BuilderRegistry,
    build_graph,
    execute_graph,
)
from pyfmi_sysml import load_architecture

from pyssp_workflow.authoring._dirs import reset_dir
from pyssp_workflow.authoring.registry import create_builder_registry


@dataclass(frozen=True)
class BuildArtifact:
    """Workflow-owned record for one graph execution receipt."""

    node: str
    builder: str
    kind: str
    path: Path


@dataclass(frozen=True)
class BuildResult:
    """The retained root SSP and every receipt produced by the graph."""

    ssp: Path
    artifacts: tuple[BuildArtifact, ...]


def _inside(path: Path, root: Path) -> bool:
    resolved = path.resolve()
    base = root.resolve()
    return resolved == base or base in resolved.parents


def _validate_output(output: Path, inputs: Sequence[Path]) -> None:
    for source in inputs:
        if _inside(source, output) or _inside(output, source):
            raise ValueError(
                f"output_dir must not overlap the read-only input {source}: {output}"
            )


def _retained_path(path: Path, workspace: Path, output: Path) -> Path:
    try:
        relative = path.resolve().relative_to(workspace.resolve())
    except ValueError:
        return path
    return output / relative


def _root_receipt(
    outputs: Mapping[str, ArtifactReceipt],
    root_key: str,
) -> ArtifactReceipt:
    try:
        receipt = outputs[root_key]
    except KeyError:
        raise RuntimeError(
            f"build graph returned no receipt for root composition {root_key!r}"
        ) from None
    if receipt.kind != "ssp":
        raise RuntimeError(
            f"root composition {root_key!r} returned {receipt.kind!r}, expected 'ssp'"
        )
    return receipt


def build_ssp(
    architecture_dir: Path | str,
    output_dir: Path | str,
    composition: str,
    *,
    fmu_root: Path | str | None = None,
    selections: Mapping[str, str] | None = None,
    configuration: str | None = None,
    producer_config: Mapping[str, str] | None = None,
    builder_options: Mapping[str, Mapping[str, object]] | None = None,
    core_definitions: bool = True,
    includes: Sequence[Path | str] = (),
    registry: BuilderRegistry | None = None,
) -> BuildResult:
    """Build and retain one root SSP through ``build_graph`` + ``execute_graph``.

    ``output_dir`` is reset only after successful execution, assembly-source
    protection, and receipt validation. The root archive is returned as
    ``BuildResult.ssp``; ``artifacts`` preserves graph
    order. Workspace receipts are remapped beneath ``output_dir`` and external
    prebuilt/source receipts retain their existing read-only paths.

    ``architecture_dir``, ``includes``, and ``fmu_root`` are read-only and must not
    overlap ``output_dir`` in either direction. ``BuildContext.publication_root``
    carries ``output_dir`` so builders can protect sources with no receipt. The
    public FMI loader selects the architecture used for graph construction and
    the build context.

    ``selections``, ``configuration``, ``producer_config``, and per-part
    ``builder_options`` reach ``BuildContext`` unchanged. ``registry=None`` creates a
    fresh explicit standard registry. A supplied registry is passed unchanged; no
    discovery, caching, parallelism, or retries are used.
    """
    architecture_path = Path(architecture_dir)
    output = Path(output_dir)
    include_paths = tuple(Path(include) for include in includes)
    source_fmu_root = Path(fmu_root) if fmu_root is not None else None
    inputs = [architecture_path, *include_paths]
    if source_fmu_root is not None:
        inputs.append(source_fmu_root)
    _validate_output(output, inputs)

    architecture = load_architecture(
        architecture_path,
        includes=include_paths,
        core_definitions=core_definitions,
        composition=composition,
        selections=selections,
    )
    graph = build_graph(architecture, composition)
    root = architecture.get_part_def(composition)
    root_key = architecture.stored_key(root)
    active_registry = registry if registry is not None else create_builder_registry()

    with tempfile.TemporaryDirectory(prefix=f"{output.name}_") as temporary:
        workspace = Path(temporary) / "workspace"
        workspace.mkdir()
        context = BuildContext(
            architecture=architecture,
            composition=graph.composition,
            output_dir=workspace,
            architecture_path=architecture_path,
            fmu_root=source_fmu_root,
            includes=include_paths,
            selections=selections if selections is not None else {},
            configuration=configuration,
            producer_config=producer_config if producer_config is not None else {},
            builder_options=builder_options if builder_options is not None else {},
            publication_root=output,
        )
        execution = execute_graph(graph, active_registry, context)
        root_receipt = _root_receipt(execution.outputs, root_key)
        root_path = Path(root_receipt.path)
        receipts = tuple(
            BuildArtifact(
                node=node.key,
                builder=execution.builders[node.key],
                kind=execution.outputs[node.key].kind,
                path=Path(execution.outputs[node.key].path),
            )
            for node in graph.nodes
        )
        original_paths = (root_path, *(artifact.path for artifact in receipts))
        missing = [path for path in original_paths if not path.exists()]
        if missing:
            raise FileNotFoundError(f"build receipts do not name existing artifacts: {missing}")
        if not _inside(root_path, workspace) or not root_path.is_file():
            raise RuntimeError(
                f"root SSP receipt is not a retained workspace file: {root_path}"
            )
        overlapping = [
            path
            for path in original_paths
            if not _inside(path, workspace)
            and (_inside(path, output) or _inside(output, path))
        ]
        if overlapping:
            raise ValueError(
                f"external artifact receipts overlap publication root "
                f"'{output}': {overlapping}"
            )

        ssp = _retained_path(root_path, workspace, output)
        artifacts = tuple(
            BuildArtifact(
                node=artifact.node,
                builder=artifact.builder,
                kind=artifact.kind,
                path=_retained_path(artifact.path, workspace, output),
            )
            for artifact in receipts
        )
        reset_dir(output)
        for child in workspace.iterdir():
            shutil.move(str(child), str(output / child.name))

    missing = [artifact.path for artifact in artifacts if not artifact.path.exists()]
    if missing:
        raise FileNotFoundError(f"build receipts do not name retained artifacts: {missing}")
    if not ssp.is_file():
        raise FileNotFoundError(f"root SSP receipt is not a retained file: {ssp}")
    return BuildResult(ssp=ssp, artifacts=artifacts)



__all__ = ["BuildArtifact", "BuildResult", "build_ssp"]
