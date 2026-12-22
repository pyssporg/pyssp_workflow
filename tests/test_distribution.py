"""The shipped metadata exposes only ``dev`` and pins the bundle in base."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.level_static

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def _section(name: str) -> str:
    text = PYPROJECT.read_text(encoding="utf-8")
    section = text.split(f"[{name}]", 1)[1]
    return section.split("\n[", 1)[0]


def _groups(name: str) -> dict[str, list[str]]:
    """Return ``group -> [requirement, ...]`` for a dependency table."""
    groups: dict[str, list[str]] = {}
    current: str | None = None
    for raw in _section(name).splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" in line and not line.startswith('"'):
            key, _, value = line.partition("=")
            current = key.strip()
            groups[current] = re.findall(r'"([^"]*)"', value)
        elif current is not None:
            groups[current].extend(re.findall(r'"([^"]*)"', line))
    return groups


def _names(requirements: list[str]) -> set[str]:
    return {re.split(r"[<>=!~ ]", requirement)[0] for requirement in requirements}


def test_only_the_dev_extra_is_shipped() -> None:
    extras = _groups("project.optional-dependencies")

    assert set(extras) == {"dev"}
    assert extras["dev"] == ["pytest>=8", "ruff>=0.6"]


def test_sysml_bundle_is_pinned_once_in_base_dependencies() -> None:
    # pycps-sysml arrives transitively from the SysML siblings. Listing it here
    # would give the same pin multiple owners and let them drift apart.
    requirements = _groups("project")["dependencies"]

    assert {"pyssp-sysml", "pyfmi-sysml", "pyfmi-interfaces"} <= _names(requirements)
    assert "pycps-sysml" not in _names(requirements)
    assert len(requirements) == len(set(requirements))


def test_builder_composition_uses_the_current_release_wheels() -> None:
    requirements = set(_groups("project")["dependencies"])

    assert {
        "pycps-build @ https://github.com/pyssporg/pycps_build/releases/download/"
        "v0.2.0/pycps_build-0.2.0-py3-none-any.whl",
        "pyfmi-sysml @ https://github.com/pyssporg/pyfmi_sysml/releases/download/"
        "v0.3.0/pyfmi_sysml-0.3.0-py3-none-any.whl",
    } <= requirements
