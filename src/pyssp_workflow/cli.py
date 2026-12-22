"""Thin command-line interface for SSP workflow builds."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from pyssp_workflow import authoring


def _assignment(value: str, expected: str) -> tuple[str, str]:
    key, separator, item = value.partition("=")
    key = key.strip()
    item = item.strip()
    if not separator or not key or not item:
        raise argparse.ArgumentTypeError(f"expected {expected}, got {value!r}")
    return key, item


def _selection(value: str) -> tuple[str, str]:
    return _assignment(value, "KEY=VARIANT")


def _producer(value: str) -> tuple[str, str]:
    return _assignment(value, "PART=BUILDER")


def _assignments(
    values: list[tuple[str, str]] | None,
    *,
    option: str,
) -> dict[str, str] | None:
    if not values:
        return None
    result: dict[str, str] = {}
    for key, value in values:
        if key in result:
            raise ValueError(f"duplicate {option} key {key!r}")
        result[key] = value
    return result


def _builder_options(path: Path | None) -> dict[str, dict[str, object]] | None:
    if path is None:
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise OSError(f"cannot read builder options {path}: {exc}") from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"invalid builder options JSON in {path}: {exc.msg} "
            f"(line {exc.lineno}, column {exc.colno})"
        ) from exc
    if not isinstance(payload, dict) or not all(
        isinstance(part, str) and isinstance(options, dict)
        for part, options in payload.items()
    ):
        raise ValueError(
            f"builder options in {path} must be a JSON object mapping "
            "part names to option objects"
        )
    return payload


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyssp-workflow",
        description="Compose SSP authoring workflows.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Build an SSP from a SysML architecture.")
    build.add_argument("architecture", type=Path, help="SysML architecture directory.")
    build.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Directory for the root SSP and build receipts.",
    )
    build.add_argument(
        "--composition",
        default="System",
        help="Root composition part definition (default: System).",
    )
    build.add_argument("--fmu-root", type=Path, help="Base directory for FMU source paths.")
    build.add_argument(
        "--include",
        action="append",
        type=Path,
        metavar="PATH",
        help="Additional read-only definition root; repeat as needed.",
    )
    build.add_argument(
        "--select",
        action="append",
        type=_selection,
        metavar="KEY=VARIANT",
        help="Select a variation-point variant; repeat as needed.",
    )
    build.add_argument("--configuration", help="Configuration name recorded as provenance.")
    build.add_argument(
        "--producer",
        action="append",
        type=_producer,
        metavar="PART=BUILDER",
        help="Choose a builder for a part; repeat as needed.",
    )
    build.add_argument(
        "--builder-options",
        type=Path,
        metavar="JSON_PATH",
        help="JSON object mapping part names to builder option objects.",
    )
    build.add_argument(
        "--no-core-definitions",
        dest="core_definitions",
        action="store_false",
        default=True,
        help="Do not add the packaged core definitions.",
    )
    return parser


def _build(args: argparse.Namespace) -> int:
    result = authoring.build_ssp(
        args.architecture,
        args.output_dir,
        args.composition,
        fmu_root=args.fmu_root,
        selections=_assignments(args.select, option="--select"),
        configuration=args.configuration,
        producer_config=_assignments(args.producer, option="--producer"),
        builder_options=_builder_options(args.builder_options),
        core_definitions=args.core_definitions,
        includes=tuple(args.include or ()),
    )
    print(f"SSP: {result.ssp}")
    for artifact in result.artifacts:
        print(
            f"Artifact: node={artifact.node} builder={artifact.builder} "
            f"kind={artifact.kind} path={artifact.path}"
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its exit status; argparse owns usage errors."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "build":
            return _build(args)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
