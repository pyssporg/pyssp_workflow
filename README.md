# `pyssp_workflow`

Composable workflows for building, running, comparing, verifying, and validating
SSP models — as plain functions and as node-ready work units.

This package **composes capabilities and owns none of them**:

| Concern | Owner |
| --- | --- |
| SSP assembly | `pyssp_standard` |
| Simulation execution | `pyssp_simulate` |
| Measurement, judgment, evidence | `pyssp_vv` |
| SysML derivation | `pyssp_sysml`, via its CLI |
| Scheduling, retries, timeouts | `sequence_extensions` |
| Composition, paths, order of work | **this package** |

The last row is the whole scope. If a function here computes a metric, a
criterion, or a verdict, it is in the wrong repository.

## Shape

```text
authoring ──> binding ──> simulate ──> compare
 (builds)     (SSP params)  (external)   (pyssp_vv.measure)
```

An analysis descriptor names the scenario SSV and SSM and the experiment window.
`authoring` turns the SysML architecture into an analysis and an exported model
SSP; `build_fixture` returns one `BuiltFixture` per analysis, with the artifact
paths under `artifacts/analyses/<model>/<analysis>` and
`artifacts/models/<model>/<analysis>/<build_name>`. Its derivations default to
`core_definitions=True`, which adds `pycps_sysml`'s packaged markers as one
include (`--core-definitions`); pass `core_definitions=False` for an
architecture that declares its own. Extra definition roots go in `includes=`,
one more `--architecture` each after the model root. `binding` writes the chosen
scenario binding into the built SSP, which is then run by `pyssp_simulate`.
`compare` measures one candidate result CSV against a reference and writes
`metrics.csv`; it produces no verdict.

Each step is a plain, importable function. `pyssp_workflow.nodes` adds scheduling
policy — retries, timeouts, parallelism — without the domain layer depending on a
flow engine.

## Modules

| Module | Surface |
| --- | --- |
| `authoring` | SysML derivation through the `pyssp` CLI, analysis/model/fixture builds, `unpack_ssp_archive` finalization, legacy checked-in SSP builds, Modelica FMU build, explicit builder registries, build reporting |
| `binding` | `bind`, which writes one scenario binding into a built SSP and returns a `BindingResult` |
| `compare` | `ResultRef`, `ComparisonRequest`, `ComparisonRecord`, and `compare_csvs` |
| `analysis` | `Experiment`, `AnalysisDescriptor`, `read_analysis_descriptor`, `Scenario`, `read_scenario`, `scenario_targets` |
| `fixture` | `BuiltFixture` and the `artifacts_root`, `analysis_dir`, and `model_dir` path helpers |
| `nodes` | optional scheduling wrappers: `derive_ssd`, `derive_ssp`, `derive_analysis`, `write_bundle` |

`compare` reads result CSVs by path and `analysis` reads the descriptor and scenario
artifacts by path; both return plain records. `binding` reads the scenario SSV
and SSM as read-only inputs. Measurement and judgment stay in `pyssp_vv`,
simulation in `pyssp_simulate`, and SSP assembly in `pyssp_standard`.

### Builder composition

`create_builder_registry` is the explicit composition root for `pycps_build`.
Each call creates a fresh `BuilderRegistry` and fresh standard builder instances
with IDs `fmu`, `interop`, `rpr`, `csv`, `scenario`, `me_to_cs`, and `ssp`, in
that registration order. Addon instances are registered afterwards as supplied.
Duplicate IDs retain `BuilderRegistry` errors. The factory never invokes
`default_registry`, `discover`, or `entry_points`.

```python
from pyssp_workflow.authoring import create_builder_registry

registry = create_builder_registry()
registry_with_addons = create_builder_registry(addons=(addon,))
```

```text
bind(build, ssv, *, set_name=None, mode="external"|"inline", ssm=None,
     mapping="attach"|"flatten", components=None) -> BindingResult
```

`mode` places the parameter set externally or inline; `mapping` keeps the SSV
member names (`attach`) or resolves them to SSP target names through the
optional SSM (`flatten`). The four placements are external attached (SSV and,
when given, SSM copied as resources), external flattened (generated
target-keyed SSV), inline attached (root set plus attached mapping), and inline
flattened (root set, or per-component sets when `components` is given).
`BindingResult` reports the SSP, mode, mapping, parameter set, resources,
written components, and parameter count. Parameters keep their SSV type
(Boolean/Integer/Real/String); value reading and mapping resolution come from
`pyssp_standard` (`SSV.parameters_by_name`, `SSM.resolve`).

```python
from pyssp_workflow.binding import bind

result = bind(build, scenario_ssv, mode="inline", mapping="flatten", ssm=scenario_ssm)
```

## Install

```bash
git clone https://github.com/pyssporg/pyssp_workflow.git
cd pyssp_workflow
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

The released wheel installs the whole runtime set as base dependencies:

```bash
pip install "pyssp-workflow @ <release-wheel-url>"   # full runtime set
pip install -e ".[dev]"                              # editable checkout plus test tools
```

The base dependencies are `experimental-pyssp-standard`, `pycps-build`,
`pyfmi-sysml`, `pyssp-simulate`, `pyssp-vv`, `sequence-extensions-flow`,
`pyssp-sysml`, and `pyfmi-interfaces`. Only `pyfmi-interfaces` is install-only.
`authoring` shells out to the `pyssp` CLI and imports public builder classes for
explicit registry composition. `pycps-sysml` arrives transitively.

## Status

Pre-alpha (`0.3.0`). The module surfaces, dependency rules, node contract, and
catalog are established. `authoring`, `binding`, `compare`, `analysis`, and `fixture`
are implemented; the optional node layer wraps SysML derivation and evidence
writing.

## Development

```bash
python -m pytest                 # full suite
python -m pytest -m "not slow"   # the CI selection
ruff check src tests             # line length 100, target py311
```

`pyproject.toml` sets `pythonpath = ["src", "tests"]`, so the suite runs against
the checkout. `tests/test_layering.py` enforces the module boundaries and CI
rejects capability code in `src/`.

## Documentation

- [Product breakdown index](docs/breakdown/README.md)
- [Intent](docs/breakdown/00-intent/intent.md)
- [Architecture and dependency rules](docs/breakdown/02-architecture/architecture.md)
- [Node catalog](docs/breakdown/02-architecture/node-catalog.md)
- [Submodules](docs/breakdown/05-operation/submodules.md)
