from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pycps_build
import pytest
from pycps_build import ArtifactReceipt, BuilderRegistry
from pyssp_standard import SSD
from pyssp_sysml.builder import SspBuilder

from pyssp_workflow import authoring
from pyssp_workflow.authoring import build as authoring_build
from pyssp_workflow.authoring import graph as authoring_graph

MODEL = """\
package Demo {
  private import PysspCore::*;
  attribute def LeafFmu :> FmuMetadata {
    attribute source = "generated/Leaf.fmu";
    attribute implementation = "CoSimulation";
  }
  part def Leaf :> FmuModel {
    attribute fmu_meta : LeafFmu;
  }
  part def Inner :> SspModel {
    part leaf : Leaf;
  }
  part def System :> SspModel {
    part inner : Inner;
  }
}
"""


def _architecture(tmp_path: Path) -> Path:
    architecture = tmp_path / "architecture"
    architecture.mkdir()
    (architecture / "Demo.sysml").write_text(MODEL, encoding="utf-8")
    return architecture


def _write_fmu(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "modelDescription.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
<fmiModelDescription fmiVersion="2.0" modelName="Leaf" guid="leaf">
  <CoSimulation modelIdentifier="Leaf"/>
  <ModelVariables/>
  <ModelStructure/>
</fmiModelDescription>
""",
        )


def _write_ssp(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ssd_path = path.parent / "SystemStructure.ssd"
    with SSD(ssd_path, mode="w") as ssd:
        ssd.new_system("System")
    with ZipFile(path, "w") as archive:
        archive.write(ssd_path, "SystemStructure.ssd")


def _snapshot(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
        if path.is_file()
    }


def _write_analysis_descriptor(
    tmp_path: Path, analysis_dir: Path, analysis: str = "baseline"
) -> None:
    assert analysis_dir.is_relative_to(tmp_path)
    analysis_dir.mkdir(parents=True, exist_ok=True)
    (analysis_dir / "analysis.json").write_text(
        json.dumps(
            {
                "model": "demo",
                "composition": "System",
                "sut": "sut",
                "analysis": analysis,
                "experiment": {
                    "name": analysis,
                    "start_time": 0.0,
                    "stop_time": 1.0,
                    "step_size": 0.1,
                },
            }
        ),
        encoding="utf-8",
    )


class _GeneratingBuilder:
    id = "generating"

    def __init__(self) -> None:
        self.contexts = []

    def rank(self, part, architecture):
        return (0,) if part.name == "Leaf" else None

    def handles(self, part, architecture):
        return self.rank(part, architecture) is not None

    def build(self, node, context):
        self.contexts.append(context)
        target = context.output_dir / "generated" / "Leaf.fmu"
        _write_fmu(target)
        receipt = target.parent / ".." / "generated" / "Leaf.fmu"
        return ArtifactReceipt(kind="fmu", path=receipt, identity="Leaf")


def _producer_registry(builder: _GeneratingBuilder) -> BuilderRegistry:
    registry = BuilderRegistry()
    registry.register(builder)
    registry.register(SspBuilder())
    return registry


@pytest.mark.level_component
def test_build_ssp_retains_root_and_artifacts_without_mutating_inputs(
    tmp_path: Path,
) -> None:
    architecture = _architecture(tmp_path)
    fmu_root = tmp_path / "fmus"
    original_fmu = fmu_root / "generated" / "Leaf.fmu"
    original_fmu.parent.mkdir(parents=True)
    original_fmu.write_bytes(b"original input must not be overwritten")
    architecture_before = _snapshot(architecture)
    fmus_before = _snapshot(fmu_root)
    producer = _GeneratingBuilder()
    registry = _producer_registry(producer)
    output = tmp_path / "out"
    producer_config = {"Leaf": "generating"}
    builder_options = {"Leaf": {"answer": 42}}

    result = authoring.build_ssp(
        architecture,
        output,
        "System",
        fmu_root=fmu_root,
        configuration="ConfiguredSystem",
        producer_config=producer_config,
        builder_options=builder_options,
        registry=registry,
    )

    assert isinstance(result, authoring.BuildResult)
    assert result.ssp == output / "System.ssp"
    assert result.ssp.is_file()
    assert len([artifact for artifact in result.artifacts if artifact.kind == "ssp"]) == 2
    root = next(artifact for artifact in result.artifacts if artifact.path == result.ssp)
    assert root.node.endswith("System")
    assert root.builder == "ssp"
    assert root.kind == "ssp"
    leaf = next(artifact for artifact in result.artifacts if artifact.kind == "fmu")
    assert leaf.builder == "generating"
    assert leaf.path.is_file()
    assert leaf.path != original_fmu
    assert all(artifact.path.exists() for artifact in result.artifacts)
    assert all(artifact.path.is_relative_to(output) for artifact in result.artifacts)
    with ZipFile(result.ssp) as archive:
        assert "SystemStructure.ssd" in archive.namelist()
        assert "resources/Leaf.fmu" in archive.namelist()
    assert producer.contexts[0].producer_config is producer_config
    assert producer.contexts[0].builder_options is builder_options
    assert _snapshot(architecture) == architecture_before
    assert _snapshot(fmu_root) == fmus_before


@pytest.mark.level_contract
def test_build_ssp_defaults_to_explicit_standard_registry_without_discovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    architecture = _architecture(tmp_path)
    fmu_root = tmp_path / "fmus"
    source_fmu = fmu_root / "generated" / "Leaf.fmu"
    _write_fmu(source_fmu)
    before = _snapshot(fmu_root)

    def forbidden(*args, **kwargs):
        raise AssertionError("implicit builder discovery is forbidden")

    monkeypatch.setattr(pycps_build, "default_registry", forbidden)
    monkeypatch.setattr(BuilderRegistry, "discover", forbidden)
    monkeypatch.setattr(pycps_build.registry, "entry_points", forbidden)

    result = authoring.build_ssp(architecture, tmp_path / "out", "System", fmu_root=fmu_root)

    assert result.ssp.is_file()
    assert {artifact.builder for artifact in result.artifacts} == {"fmu", "ssp"}
    prebuilt = next(artifact for artifact in result.artifacts if artifact.kind == "fmu")
    assert prebuilt.path == source_fmu
    assert prebuilt.path.is_file()
    assert _snapshot(fmu_root) == before


@pytest.mark.level_component
def test_build_ssp_rejects_absolute_prebuilt_source_beneath_existing_output(
    tmp_path: Path,
) -> None:
    """Publication must not delete an absolute read-only FMU it packaged."""
    architecture = tmp_path / "architecture"
    architecture.mkdir()
    output = tmp_path / "out"
    source = output / "read-only" / "Leaf.fmu"
    _write_fmu(source)
    (architecture / "Demo.sysml").write_text(
        MODEL.replace("generated/Leaf.fmu", str(source)), encoding="utf-8"
    )
    sentinel = output / "previous.txt"
    sentinel.write_text("keep me", encoding="utf-8")
    before = _snapshot(output)

    with pytest.raises(ValueError, match="publication root"):
        authoring.build_ssp(
            architecture,
            output,
            "System",
            fmu_root=tmp_path / "fmus",
        )

    assert _snapshot(output) == before


@pytest.mark.level_component
def test_build_ssp_rejects_include_only_symlink_target_beneath_existing_output(
    tmp_path: Path,
) -> None:
    """Metadata-only assembly must protect a fallback target with no receipt."""
    architecture = tmp_path / "architecture"
    architecture.mkdir()
    (architecture / "Demo.sysml").write_text(
        """package Demo {
          private import PysspCore::*;
          part def System :> SspModel { part leaf : IncludedLeaf; }
        }
        """,
        encoding="utf-8",
    )
    include = tmp_path / "include"
    include.mkdir()
    (include / "Included.sysml").write_text(
        """package Demo {
          private import PysspCore::*;
          attribute def LeafFmu :> FmuMetadata {
            attribute source = "models/Leaf.fmu";
            attribute implementation = "CoSimulation";
          }
          part def IncludedLeaf :> FmuModel { attribute fmu_meta : LeafFmu; }
        }
        """,
        encoding="utf-8",
    )
    output = tmp_path / "out"
    source = output / "read-only" / "Leaf.fmu"
    _write_fmu(source)
    sentinel = output / "previous.txt"
    sentinel.write_text("keep me", encoding="utf-8")
    link = tmp_path / "fmus" / "models" / "Leaf.fmu"
    link.parent.mkdir(parents=True)
    link.symlink_to(source)
    before = _snapshot(output)

    with pytest.raises(ValueError, match="publication root"):
        authoring.build_ssp(
            architecture,
            output,
            "System",
            fmu_root=tmp_path / "fmus",
            includes=(include,),
        )

    assert _snapshot(output) == before


@pytest.mark.level_unit
@pytest.mark.parametrize("input_kind", ["architecture", "include", "fmu_root"])
@pytest.mark.parametrize("overlap", ["contains", "inside", "equal"])
def test_build_ssp_rejects_bidirectional_output_input_overlap_before_loading(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    input_kind: str,
    overlap: str,
) -> None:
    output = tmp_path / "out"
    inputs = {
        "architecture": tmp_path / "architecture",
        "include": tmp_path / "include",
        "fmu_root": tmp_path / "fmus",
    }
    if overlap == "contains":
        inputs[input_kind] = output / "input"
    elif overlap == "inside":
        output = inputs[input_kind] / "out"
    else:
        output = inputs[input_kind]
    for path in inputs.values():
        path.mkdir(parents=True, exist_ok=True)
    (inputs["architecture"] / "Demo.sysml").write_text(MODEL, encoding="utf-8")

    def load_forbidden(*args, **kwargs):
        raise AssertionError("overlap must be rejected before architecture loading")

    monkeypatch.setattr(authoring_graph, "load_architecture", load_forbidden)

    with pytest.raises(ValueError, match="output_dir"):
        authoring.build_ssp(
            inputs["architecture"],
            output,
            "System",
            fmu_root=inputs["fmu_root"],
            includes=(inputs["include"],),
            registry=BuilderRegistry(),
        )


class _StopBuild(Exception):
    pass


@pytest.mark.level_unit
@pytest.mark.parametrize("core_definitions", [True, False])
def test_build_ssp_forwards_selected_loader_and_documented_build_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, core_definitions: bool
) -> None:
    architecture = _architecture(tmp_path)
    fmu_root = tmp_path / "fmus"
    fmu_root.mkdir()
    include = tmp_path / "Included.sysml"
    include.write_text("package Included {}\n", encoding="utf-8")
    loaded = authoring_graph.load_architecture(architecture)
    load_calls = []
    registry = BuilderRegistry()
    contexts = []

    def load_once(
        source, *, includes=(), core_definitions=True, composition=None, selections=None
    ):
        load_calls.append(
            (source, tuple(includes), core_definitions, composition, selections)
        )
        return loaded

    def stop(graph, candidate, context):
        assert candidate is registry
        contexts.append(context)
        raise _StopBuild

    monkeypatch.setattr(authoring_graph, "load_architecture", load_once)
    monkeypatch.setattr(authoring_graph, "execute_graph", stop)
    selections = {"source": "stepImplementation"}
    producer_config = {"Leaf": "generating"}
    builder_options = {"Leaf": {"csv_path": "signals.csv"}}

    with pytest.raises(_StopBuild):
        authoring.build_ssp(
            architecture,
            tmp_path / "out",
            "System",
            fmu_root=fmu_root,
            selections=selections,
            configuration="StepSystem",
            producer_config=producer_config,
            builder_options=builder_options,
            core_definitions=core_definitions,
            includes=(include,),
            registry=registry,
        )

    assert load_calls == [
        (architecture, (include,), core_definitions, "System", selections)
    ]
    assert load_calls[0][-1] is selections
    context = contexts[0]
    assert context.architecture is loaded
    assert context.composition == "System"
    assert context.architecture_path == architecture
    assert context.fmu_root == fmu_root
    assert context.publication_root == tmp_path / "out"
    assert context.includes == (include,)
    assert context.selections is selections
    assert context.configuration == "StepSystem"
    assert context.producer_config is producer_config
    assert context.builder_options is builder_options


@pytest.mark.level_unit
@pytest.mark.parametrize(
    "invalid", ["missing_artifact", "external_root", "external_artifact"]
)
def test_build_ssp_invalid_receipts_preserve_existing_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    invalid: str,
) -> None:
    architecture = _architecture(tmp_path)
    output = tmp_path / "out"
    output.mkdir()
    sentinel = output / "previous.txt"
    sentinel.write_text("keep me", encoding="utf-8")
    if invalid == "external_artifact":
        _write_fmu(output / "read-only" / "Leaf.fmu")
    before = _snapshot(output)
    registry = BuilderRegistry()

    def fake_execute(graph, candidate, context):
        assert candidate is registry
        external_root = tmp_path / "external.ssp"
        if invalid == "external_root":
            _write_ssp(external_root)
        outputs = {}
        builders = {}
        for node in graph.nodes:
            name = node.part_def.name
            kind = "fmu" if name == "Leaf" else "ssp"
            path = context.output_dir / name / f"{name}.{kind}"
            if name == "System" and invalid == "external_root":
                path = external_root
            if name == "Leaf" and invalid == "external_artifact":
                path = output / "read-only" / "Leaf.fmu"
            if not (
                name == "Leaf"
                and invalid in {"missing_artifact", "external_artifact"}
            ):
                if kind == "fmu":
                    _write_fmu(path)
                else:
                    _write_ssp(path)
            outputs[node.key] = ArtifactReceipt(kind=kind, path=path, identity=name)
            builders[node.key] = "fake"
        return SimpleNamespace(outputs=outputs, builders=builders)

    monkeypatch.setattr(authoring_graph, "execute_graph", fake_execute)
    if invalid == "missing_artifact":
        expected = FileNotFoundError
    elif invalid == "external_artifact":
        expected = ValueError
    else:
        expected = RuntimeError

    with pytest.raises(expected, match="receipt"):
        authoring.build_ssp(architecture, output, "System", registry=registry)

    assert sentinel.read_text(encoding="utf-8") == "keep me"
    assert _snapshot(output) == before


@pytest.mark.level_component
def test_build_model_opt_in_uses_graph_and_existing_archive_finalizer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    architecture = _architecture(tmp_path)
    registry = BuilderRegistry()
    calls = []

    def fake_build(architecture_dir, output_dir, composition, **kwargs):
        calls.append((architecture_dir, output_dir, composition, kwargs))
        archive = Path(output_dir) / "System.ssp"
        _write_ssp(archive)
        return authoring.BuildResult(ssp=archive, artifacts=())

    def legacy_forbidden(*args, **kwargs):
        raise AssertionError("registry opt-in must not invoke the legacy derivation")

    monkeypatch.setattr(authoring_build, "build_ssp", fake_build)
    monkeypatch.setattr(authoring_build, "derive_ssp_from_sysml", legacy_forbidden)
    model = tmp_path / "model"
    producer_config = {"Leaf": "generating"}
    builder_options = {"Leaf": {"answer": 42}}

    result = authoring.build_model(
        architecture,
        model,
        "System",
        fmu_root=tmp_path / "fmus",
        selections={"source": "step"},
        configuration="StepSystem",
        producer_config=producer_config,
        builder_options=builder_options,
        includes=(),
        registry=registry,
    )

    assert result == model
    assert (model / "SystemStructure.ssd").is_file()
    assert len(calls) == 1
    assert calls[0][0] == architecture
    assert calls[0][2] == "System"
    assert calls[0][3]["registry"] is registry
    assert calls[0][3]["selections"] == {"source": "step"}
    assert calls[0][3]["configuration"] == "StepSystem"
    assert calls[0][3]["producer_config"] is producer_config
    assert calls[0][3]["builder_options"] is builder_options


@pytest.mark.level_unit
@pytest.mark.parametrize("option", ["producer_config", "builder_options"])
def test_legacy_model_and_fixture_routes_reject_graph_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, option: str
) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("invalid legacy routes must fail before derivation")

    monkeypatch.setattr(authoring_build, "derive_ssp_from_sysml", forbidden)
    monkeypatch.setattr(authoring_build, "build_analysis", forbidden)
    value = {"Leaf": "generating"} if option == "producer_config" else {"Leaf": {}}

    with pytest.raises(ValueError, match="graph-backed"):
        authoring.build_model(
            tmp_path / "architecture", tmp_path / "model", "System", **{option: value}
        )
    with pytest.raises(ValueError, match="graph-backed"):
        authoring.build_fixture(
            model_dir=tmp_path / "fixture",
            repo_root=tmp_path,
            analyses=("baseline",),
            **{option: value},
        )


@pytest.mark.level_unit
def test_build_fixture_forwards_options_without_changing_return_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model_dir = tmp_path / "models" / "ssp" / "demo"
    architecture = model_dir / "architecture"
    architecture.mkdir(parents=True)
    registry = BuilderRegistry()
    producer_config = {"Leaf": "generating"}
    builder_options = {"Leaf": {"answer": 42}}
    model_calls = []

    def fake_analysis(*args, **kwargs):
        analysis_dir = Path(args[1])
        _write_analysis_descriptor(tmp_path, analysis_dir, args[2])
        return analysis_dir / "analysis.json"

    def fake_model(*args, **kwargs):
        model_calls.append(kwargs)
        return Path(args[1])

    monkeypatch.setattr(authoring_build, "build_analysis", fake_analysis)
    monkeypatch.setattr(authoring_build, "build_model", fake_model)

    builds = authoring.build_fixture(
        model_dir=model_dir,
        repo_root=tmp_path,
        model_name="demo",
        analyses=("baseline", "second"),
        producer_config=producer_config,
        builder_options=builder_options,
        registry=registry,
    )

    assert len(model_calls) == 2
    for call in model_calls:
        assert call["registry"] is registry
        assert call["producer_config"] is producer_config
        assert call["builder_options"] is builder_options
    build = builds["baseline"]
    assert build.model_dir == (
        tmp_path / "artifacts" / "models" / "demo" / "baseline" / "model"
    )
    assert build.analysis_dir == (
        tmp_path / "artifacts" / "analyses" / "demo" / "baseline"
    )
