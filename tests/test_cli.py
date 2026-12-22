from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from pyssp_workflow import cli

pytestmark = pytest.mark.level_contract


def _result(tmp_path: Path) -> SimpleNamespace:
    output = tmp_path / "output"
    return SimpleNamespace(
        ssp=output / "System",
        artifacts=(
            SimpleNamespace(
                node="Controller",
                builder="csv",
                kind="fmu",
                path=output / "Controller.fmu",
            ),
        ),
    )


def _stub_build(
    monkeypatch: pytest.MonkeyPatch,
    result: SimpleNamespace,
) -> dict[str, object]:
    call: dict[str, object] = {}

    def fake_build_ssp(*args, **kwargs):
        call["args"] = args
        call["kwargs"] = kwargs
        return result

    monkeypatch.setattr(cli.authoring, "build_ssp", fake_build_ssp, raising=False)
    return call


def test_build_defaults_delegate_and_print_receipts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    result = _result(tmp_path)
    call = _stub_build(monkeypatch, result)
    architecture = tmp_path / "architecture"
    output = tmp_path / "output"

    status = cli.main(["build", str(architecture), "--output-dir", str(output)])

    assert status == 0
    assert call == {
        "args": (architecture, output, "System"),
        "kwargs": {
            "fmu_root": None,
            "selections": None,
            "configuration": None,
            "producer_config": None,
            "builder_options": None,
            "core_definitions": True,
            "includes": (),
        },
    }
    captured = capsys.readouterr()
    artifact = result.artifacts[0]
    assert captured.out == (
        f"SSP: {result.ssp}\n"
        f"Artifact: node={artifact.node} builder={artifact.builder} "
        f"kind={artifact.kind} path={artifact.path}\n"
    )
    assert captured.err == ""


def test_build_forwards_all_options(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call = _stub_build(monkeypatch, _result(tmp_path))
    options_path = tmp_path / "builder-options.json"
    options_path.write_text(
        json.dumps({"Controller": {"copy_source_csv": True, "step_size": 0.1}}),
        encoding="utf-8",
    )
    first_include = tmp_path / "common"
    second_include = tmp_path / "vendor"

    status = cli.main(
        [
            "build",
            str(tmp_path / "architecture"),
            "--output-dir",
            str(tmp_path / "output"),
            "--composition",
            "DemoSystem",
            "--fmu-root",
            str(tmp_path / "fmus"),
            "--include",
            str(first_include),
            "--include",
            str(second_include),
            "--select",
            "source=stepImplementation",
            "--select",
            "controller = csvImplementation",
            "--configuration",
            "Baseline",
            "--producer",
            "Controller=csv",
            "--builder-options",
            str(options_path),
            "--no-core-definitions",
        ]
    )

    assert status == 0
    assert call["kwargs"] == {
        "fmu_root": tmp_path / "fmus",
        "selections": {
            "source": "stepImplementation",
            "controller": "csvImplementation",
        },
        "configuration": "Baseline",
        "producer_config": {"Controller": "csv"},
        "builder_options": {
            "Controller": {"copy_source_csv": True, "step_size": 0.1}
        },
        "core_definitions": False,
        "includes": (first_include, second_include),
    }


@pytest.mark.parametrize(
    ("option", "value", "expected"),
    [
        ("--select", "source", "KEY=VARIANT"),
        ("--select", "=stepImplementation", "KEY=VARIANT"),
        ("--producer", "Controller=", "PART=BUILDER"),
    ],
)
def test_malformed_assignments_remain_argparse_errors(
    option: str,
    value: str,
    expected: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        cli.main(["build", "architecture", "--output-dir", "output", option, value])

    assert raised.value.code == 2
    captured = capsys.readouterr()
    assert "usage: pyssp-workflow build" in captured.err
    assert expected in captured.err
    assert captured.out == ""


def test_invalid_builder_options_json_is_a_concise_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    call = _stub_build(monkeypatch, _result(tmp_path))
    options_path = tmp_path / "builder-options.json"
    options_path.write_text("{not json", encoding="utf-8")

    status = cli.main(
        [
            "build",
            "architecture",
            "--output-dir",
            "output",
            "--builder-options",
            str(options_path),
        ]
    )

    assert status == 1
    assert call == {}
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"error: invalid builder options JSON in {options_path}:")
    assert "Traceback" not in captured.err


@pytest.mark.parametrize("payload", [[], {"Controller": True}])
def test_builder_options_require_part_option_objects(
    payload: object,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    call = _stub_build(monkeypatch, _result(tmp_path))
    options_path = tmp_path / "builder-options.json"
    options_path.write_text(json.dumps(payload), encoding="utf-8")

    status = cli.main(
        [
            "build",
            "architecture",
            "--output-dir",
            "output",
            "--builder-options",
            str(options_path),
        ]
    )

    assert status == 1
    assert call == {}
    captured = capsys.readouterr()
    assert "must be a JSON object mapping part names to option objects" in captured.err


def test_build_failure_uses_stderr_and_nonzero_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_build(*args, **kwargs):
        raise RuntimeError("no builder claims Controller")

    monkeypatch.setattr(cli.authoring, "build_ssp", fail_build, raising=False)

    status = cli.main(["build", "architecture", "--output-dir", "output"])

    assert status == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "error: no builder claims Controller\n"


def test_build_help_lists_the_complete_option_surface(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as raised:
        cli.main(["build", "--help"])

    assert raised.value.code == 0
    output = capsys.readouterr().out
    for option in (
        "--output-dir",
        "--composition",
        "--fmu-root",
        "--include",
        "--select",
        "--configuration",
        "--producer",
        "--builder-options",
        "--no-core-definitions",
    ):
        assert option in output


def test_module_entry_point_runs_build_help() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "pyssp_workflow.cli", "build", "--help"],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode == 0
    assert "usage: pyssp-workflow build" in completed.stdout
    assert completed.stderr == ""
