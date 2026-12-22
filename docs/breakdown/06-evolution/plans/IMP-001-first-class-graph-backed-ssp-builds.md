# IMP-001 — First-class graph-backed SSP builds

## Intent

Record the corrected builder-led implementation and its editable evidence while
keeping `IMP-001` selected for released-wheel verification. SSP assembly uses
metadata, workflow remains thin, and no receipt-driven or staging-era claim
survives in current state.

## Scope

`pyfmi_sysml` owns selected architecture loading and metadata-relative producer
targets. `pyssp_sysml` owns metadata-based resource resolution across primary
output and read-only fallback roots without `context.outputs` or FMU receipts.
Workflow owns thin graph execution, generic output safety/publication, opaque
options, fixture sequencing/finalization, and result records, with no metadata
staging or target scanning.

Generic `BuildContext.publication_root` carries the final destination to assembly
source guards. Generated artifacts and the root publish beneath output; external
prebuilt result receipts may remain read-only external paths. Current-state
updates record the verified implementation. Only compatible released wheels and
clean-install verification remain.

Legacy fixture behavior, binding, caching, parallelism, retries, commits, pushes,
and releases stay unchanged or excluded. No unreleased dependency pin is allowed.

## Steps

1. **Corrected decisions and baseline.** `AD-008` governs builder-led metadata
   assembly. `AD-009` records the additional generic publication-root contract
   without replacing it. The release gate and two unrelated baseline failures
   remain explicitly separate from completed editable work.
2. **Selected loading and producer targets.** The `pyfmi_sysml` implementation
   resolves selections once with configuration as provenance and confines
   metadata-relative targets to owned output. Real typed Step/Sine and body
   oneStage/twoStages cases plus `..` guards close findings 1 and 4.
3. **Metadata-led SSP resources.** The `pyssp_sysml` implementation resolves
   primary-output and fallback sources from metadata without re-selection,
   `context.outputs`, or FMU receipts. Include-only GainOffset acceptance closes
   finding 6.
4. **Thin workflow and safe publication.** Workflow deleted metadata staging and
   target scanning. Bidirectional overlap checks, pre-reset result validation,
   and opaque `producer_config`/`builder_options` forwarding close findings 2, 3,
   and 5. `publication_root` plus assembly metadata-source guards protects
   absolute, fallback, and include-only sources before output is reset.
5. **Corrected acceptance.** Generated CSV, prebuilt CLI, typed and body variants,
   include-only GainOffset, and opt-in `build_model`/`build_fixture` cases pass.
   External prebuilt receipts remain read-only external paths; generated receipts
   and the root remain beneath output. All six review findings have regressions.
6. **Evidence-led state.** Product, architecture, distribution, verification,
   operation, IMP, and plan records now describe the corrected code and final
   evidence. Keep this plan active and `IMP-001` selected solely for compatible
   released wheels and clean-install API/CLI/real-fixture verification.

## Acceptance

- Selected loading resolves once with provenance; FMI targets reject `..` escapes
  and selections control graph construction and packaged resources.
- Output/input overlap is rejected in both directions before loading. Invalid or
  missing result paths preserve previous output.
- `BuildContext.publication_root` and assembly metadata-source guards prevent
  publication from deleting absolute, fallback, or include-only sources beneath
  output, including sources with no receipt.
- Opt-in model and fixture builds forward required producer options; legacy
  routing rejects graph-only options and binding remains separate.
- SSP assembly never reads `context.outputs` or FMU receipts. Include-only
  prebuilt FMUs resolve from metadata and read-only fallback roots.
- Generated receipts and the root publish beneath output; external prebuilt
  receipts remain valid read-only external paths.
- Real typed Step/Sine, body oneStage/twoStages, include-only GainOffset,
  generated CSV, prebuilt CLI, and both opt-in fixture routes pass.
- Final suites and lint have the recorded editable results with no new workflow
  failures. Current-state records match that code and evidence.
- Overall IMP completion still requires compatible released wheels and a clean
  install repeating the corrected acceptance cases.

## Verification

- `python -m pytest -m 'not slow'` in `pyfmi_sysml`: 363 passed, 9 skipped,
  4 deselected.
- `python -m pytest` in `pyssp_sysml`: 463 passed.
- `python -m pytest -m 'not slow'` in `pycps_build`: 21 passed.
- `python -m pytest ../ssp_references/tests/test_graph_fixture.py`: 20 passed,
  with one existing scenario warning. This includes typed Step/Sine, body
  oneStage/twoStages, include-only GainOffset, generated CSV, prebuilt CLI, and
  both opt-in fixture acceptance routes.
- `python -m pytest` in `pyssp_workflow`: 133 passed, 2 failed. Only
  `test_write_bundle_persists_evidence_json_under_out_dir` and
  `test_nodes_require_the_flow_subpackage_not_just_its_parent` failed; both are
  the same unrelated pre-existing failures.
- Ruff passed in `pycps_build`, `pyfmi_sysml`, `pyssp_sysml`, `pyssp_workflow`,
  and the changed `ssp_references` test.
- Code inspection confirms one selected load with provenance, metadata primary
  output plus read-only fallback resolution, no assembly receipt consumption,
  no workflow metadata staging/target scanning, and publication guards for
  absolute/fallback/include-only sources.
- Durable docs and generated surfaces were regenerated after the corrected
  implementation. All eight authored nodes passed `bda` with zero findings.
  `bdf check --strict` exits 1 on the unchanged pre-existing store debt: 28
  authoring hard findings, 17 warnings, and 20 structural hard findings, with
  zero new findings. `bdf node-size --strict` retains two pre-existing HARD
  results. `AD-009` is accepted as a related contract; `AD-008` was not rewritten.
- Released-wheel verification remains pending. No network release check or clean
  wheel install occurred; editable evidence does not close this final gate.

## Stop condition

Re-open implementation planning if assembly reads receipts or `context.outputs`,
workflow regains metadata staging or target scanning, publication can delete a
read-only source, or any corrected regression fails. Do not treat historical
AD-007 evidence as proof of the corrected design.

Block overall IMP completion, implemented-stage closure, and every release or
released-wheel compatibility claim until compatible released wheels pass a clean
install and the corrected API/CLI/real-fixture cases. Keep `IMP-001` selected.
