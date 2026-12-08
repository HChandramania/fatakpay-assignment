# Progress

Updated 2026-12-07 (Asia/Calcutta).

| Phase | Status | Observed outcome |
|---|---|---|
| 0 Audit/scaffold | conditional | 100/100 schema-valid calls; 790 utterances; 16 provisional similarity groups; gate reached |
| 1 Annotations | conditional | Infrastructure pass; policy/group split frozen; human annotation gate 0/100 |
| 1B Acceleration | conditional | Import/review/support infrastructure ready; actual permission-gated suggestions and human review pending |
| 2 Rules | not started | No detection engines implemented |
| 3 ML | not started | No training or dependencies installed |
| 4 LLM | not started | Groq primary / OpenRouter alternative; shared configurable transport planned; local inference out of scope; external processing blocked |
| 5 Evaluation | not started | No labels or model metrics |
| 6 App/deploy | not started | No app or deployment |
| 7 Report/submission | not started | Dataset audit only; no technical PDF |

## Phase 0 changes

Added `.gitignore`, `requirements.txt`, `pytest.ini`, `README.md`, `src/__init__.py`,
`src/audit.py`, `scripts/inspect_dataset.py`, `tests/test_audit.py`,
`tests/fixtures/synthetic_call.json`, `docs/DATASET_AUDIT.md` and this file.
Created ignored `results/private/inventory.json` and `audit_summary.json` plus pytest scratch.
No original files were changed. All 100 source hashes match inventory after the audit.
No labels, split, training, detector implementations, external inference, installs or Git mutations.

## Commands and observed outcomes

- `Get-Content -Raw AGENTS.md`, `Get-Content -Raw PRD.md`, `Get-Content -Raw TRD.md`,
  `Get-Content -Raw 'AI_ML_Engineer_Assignment_Loan_Collection (2).md'`: read completely
  before edits. Existing project contained these documents and the dataset directory only.
- `rg --files` with JSON/archive/tabular exclusions; `Get-ChildItem -Force`:
  located documents and dataset, without printing private filenames or content.
- `git status --short`, `git rev-parse --show-toplevel`, `git ls-files -- .`:
  parent Desktop is Git root; unrelated changes present, no project files tracked.
  Subsequent status inspections scoped with `-- .`. Unrelated work preserved.
- Local Python environment check using importlib.metadata/shutil: Python 3.13.15,
  pytest 9.1.1, pydantic 2.13.5; proposed ML/app packages absent.
- `Get-CimInstance Win32_ComputerSystem`, `Win32_Processor`, `Win32_VideoController`:
  denied by Windows. Local ctypes GlobalMemoryStatusEx, os.cpu_count and registry fallback:
  16 logical CPUs, 15.37 GiB RAM / 2.17 GiB available; integrated AMD Radeon reported.
- `ollama --version`: client 0.31.1, no running instance. Local manifest count 0.
  Standard-library no-proxy GET `http://127.0.0.1:11434/api/tags` failed with URLError;
  no transcript payload or external request. No model inference attempted.
- `python -m scripts.inspect_dataset --source loan-collection-conversational-data`:
  exit 0; all 100 files/790 utterances inspected. No structural/chronology issues;
  0 exact duplicate groups; 396 near-duplicate pairs; 16 connected groups.
  Aggregate report and ignored private inventory written. Supplementary local regex counts
  and group-size distribution recorded in DATASET_AUDIT.md; these are screening only.
- Initial `python -m pytest -q`: 15 passed, 0 failed, 1 setup error, 0 skipped;
  OS temporary-directory permission denied. No application defect implicated.
- `python -m pytest -q --basetemp=results/private/pytest-temp-phase0`:
  16 passed, 0 failed, 0 errors, 0 skipped in 0.16s.
- After pytest.ini configured an ignored workspace temporary directory,
  `python -m pytest -q`: **16 passed, 0 failed, 0 errors, 0 skipped in 0.22s**.
- `python -m compileall -q src scripts tests`: exit 0.
- `git check-ignore -- loan-collection-conversational-data results/private/inventory.json
  results/private/audit_summary.json`: all three paths ignored.
- Local SHA-256 recheck against private inventory: **100/100 original source files unchanged**.

## Assumptions, limits and gate

Audit is programmatic, not semantic annotation. English-oriented script/cue findings are
heuristic. Dataset privacy is assumed regardless of cue counts. Near-duplicate components
are conservative template/leakage candidates; label inheritance is prohibited.
No class prevalence or evaluation feasibility by endpoint is known before reviewed labels.
Only 16 groups means held-out uncertainty; target approximately 80/20 by whole groups,
not random utterances/calls. See DATASET_AUDIT.md for methodology and rubric proposals.

At the end of Phase 0, the proposed next action was Phase 1 after owner confirmation of rubric, reviewer plan
and grouped split approach. Aim for review of all 100 short calls, blind held-out labels
and provenance; otherwise restrict claims to the reviewed subset. No split is frozen yet.
Local LLM setup/download choice needs later approval and memory checks. Public hosting
capability remains unverified. Parent Git root needs careful isolated publication later.

**Phase 0 verdict: CONDITIONAL GO. Stopped at Phase 0 gate.**


## Phase 1 ? infrastructure pass; human annotation gate

The owner accepted Phase 0 and authorized Phase 1 infrastructure on 2026-12-07. This
section supersedes the earlier Phase 0 next-step proposal. Phases 2-7 remain not started.

### Changes and observed results

- Reread all six required documents before changes.
- Initialized a dedicated project `.git` boundary on main. No parent work was changed;
  no staging, commits, remote, pushes or deployment. Fail-closed .gitignore, local
  .githooks/pre-commit and scripts/check_public_files.py protect public paths.
- Added docs/ANNOTATION_GUIDELINES.md v1, frozen by private hash. Created private grouping
  review and partition_v1.json. Retained 16 groups / 396 edges after all 4,950 pair checks.
  No below-threshold transitive pairs; minimum within-group .9063 vs maximum cross .6222.
- Frozen split: **80 development calls / 13 groups; 20 test calls / 3 groups**.
  Call overlap 0, group overlap 0. Source hashes match **100/100**.
- Added src/partition.py, src/annotations.py, src/annotation_ui.py and static local
  src/annotation_ui.html; scripts/prepare_annotations.py, annotate.py and
  validate_annotations.py; tests/test_annotations.py. Updated README/requirements comments.
- Local browser annotation utility: no external dependencies/services, original evidence
  IDs/roles/times, label/event selections, notes, ambiguity, human attestation, atomic
  autosave/resume, navigation, progress and validated private JSON exports. Development
  sessions read only development content. No real annotation records created.
- No packages or models downloaded. No target-label generation, engines or training.

### Commands and verification

- `git init --initial-branch=main`; `git rev-parse --show-toplevel`: project root now local.
- Initial `git config --local core.hooksPath .githooks` was permission-denied; approved
  explicit `git --git-dir=<project>/.git config core.hooksPath .githooks` succeeded.
  `git config --get core.hooksPath` returns .githooks; `git hook run pre-commit` passes.
  Parent status inspection needed a command-scoped safe.directory override for the known
  parent path due sandbox ownership; no global safe.directory or parent config was changed.
- `python -m scripts.prepare_annotations`: first freeze verified all 100 hashes and
  created 80/20 split. Repeated run: existing freeze verified, no files overwritten.
- `python -m scripts.annotate --help`: command entry point works.
- `python -m scripts.annotate --partition development --check`: expected 80, complete 0.
- `python -m scripts.annotate --partition test --check`: expected 20, complete 0.
- `python -m scripts.validate_annotations`: both queues structurally valid; 0 reviewed.
- `python -m scripts.validate_annotations --require-complete`: expected exit 1,
  BATCH_COVERAGE_INCOMPLETE for both queues. This is the intentional human gate.
- Iterative `python -m pytest -q` runs exposed synthetic fixture/setup mistakes (identical
  fixture hashes in separate groups, same-turn ambiguity fixture, misplaced test assertion)
  that were corrected. The original 16 tests remained passing throughout.
  Final full run: **66 passed, 0 failed, 0 errors, 0 skipped in 1.24s**.
- `python -m compileall -q src scripts tests`: exit 0.
- Extracted static UI JavaScript to ignored scratch; `node --check
  results/private/ui_syntax.js`: exit 0 (Node 24.18.0). The first extraction used the wrong
  default text encoding and did not create the file; explicit UTF-8 extraction fixed it.
- Synthetic controller/HTTP tests check saving, resume, export, explicit human attestation,
  loopback binding, token routes, Host/Origin boundaries, no-store and safe errors.
  No real browser review or screenshot captured customer data.
- `python -m scripts.check_public_files`: public candidates only, 0 blocked.
  `git ls-files`, `git diff --cached --name-only`, `git remote`: empty.
- Local aggregate isolation check: all 100 source files and all checked private generated
  files ignored; unknown-copy and secret probes ignored; 0 call/group overlap; grouping
  code hash matches freeze; parent tracked-status fingerprint unchanged. Check artifacts
  remain under ignored results/private and contain no transcript text.

### Limits and next human action

Infrastructure verdict **GO for human annotation**; Phase 1 gold coverage still pending
at **0/100 reviewed calls**, not fabricated or weak-labeled. Budget 75-120 minutes including
adjudication, recalibrate after first 10 reviewed development calls. No class support is
known. Three held-out groups limit statistical independence. A second reviewer and human
rubric pilot have not occurred. Final reviewed labels must be frozen after annotation.

Launch `python -m scripts.annotate --partition development --reviewer OWNER`, then use a
separate deliberate test session. The final interface uses a local browser because the
no-raw-console rule excludes terminal transcript display and Streamlit/Tkinter are absent.
This justified local listener is not a production backend or submission app.

Do not begin any detector/prompt/model development until the human label gate is resolved
and the next phase is explicitly authorized. No external services or downloads authorized.

Final post-documentation verification: `python -m pytest -q` **66 passed in 1.24s**;
compileall, Node UI syntax check, public guard and hook all passed. Final ignore sweep
covered **143 existing sensitive/probe paths, all ignored**, with **27 public candidates,
0 blocked**, 0 staged/tracked files, 0 real annotation-session files, 100/100 unchanged
source hashes, matching policy/grouping code hashes and unchanged parent tracked status.


## Phase 1B ? annotation acceleration and hosted architecture

The owner accepted Phase 1 infrastructure and authorized Phase 1B. This section supersedes
historical local-LLM recommendations in the Phase 0/1 records; those observations remain
history. Current decision: Groq primary, OpenRouter alternative, one OpenAI-compatible
transport contract with provider/model/HTTPS base URL/credentials configurable. Local LLM
inference/downloads/runtimes are excluded. Actual-data external processing requires explicit
destination/data authorization AND reviewed de-identification; no APIs during Phase 1B.
ProviderConfig/.env.example and a transport Protocol define configuration/interface only;
there is no sender or detection engine. No credentials were read or collected.

Changed AGENTS.md, PRD.md and TRD.md to reflect that decision. Preserved the frozen rubric,
partition and grouping implementation bytes. Added development-only permission/provenance-
validated, atomic, no-overwrite suggestion import; original suggestions and continuous
before/after review history; explicit human accept/correct/reject; dynamic unreviewed and
ambiguous filters. AI provisional records cannot claim human review. Reviewed assisted
records keep human_assisted origin. Test assistance is rejected at import and validation.
Added development-only class-support accounting and privacy-safe owner instructions.
No suggestions were generated because external processing is not authorized and local
inference is out of scope; no approval records, labels or human attestations were invented.

Current development coverage observed from the real store: 80 missing, 0 AI-provisional,
0 human drafts, 0 rejected drafts, 0 reviewed manual and 0 reviewed assisted. All 80 calls
remain incomplete. Reviewed positive/negative/ambiguous support is 0 for each endpoint;
request/completion/disclosure reviewed support is also 0. These zeros mean no reviewed
labels, NOT an all-negative corpus. Class distributions are unknown. Held-out labels were
not read for development decisions; the support script only loads development sources.

Commands/outcomes and final verification are recorded below after the final test run.
Stop before training, threshold tuning or final evaluation. Human review remains the gate.


### Phase 1B commands and outcomes

- Reread AGENTS.md, PRD.md, TRD.md, DATASET_AUDIT.md, ANNOTATION_GUIDELINES.md,
  PHASE_1_REPORT.md and PROGRESS.md, then relevant code/tests before changes.
- `python -m pytest -q`: initial compatibility run 66 passed; successive acceleration
  runs 93 passed; final regression run **94 passed, 0 failed/errors/skipped in 3.24s**.
  The original 16 and all 66 pre-Phase-1B tests remain unchanged and pass.
- `python -m compileall -q src scripts tests`: exit 0.
- Extracted static UI script to ignored results/private/ui_syntax.js;
  `node --check results/private/ui_syntax.js`: exit 0.
- `python -m scripts.validate_annotations --partition development`: expected 80, complete
  0, remaining 80, ambiguity 0, errors empty. No test labels opened.
- `scripts.class_support.main()` executed locally with captured aggregate stdout; private
  development_class_support.json inspected as aggregates: 80 missing, 0 provisional,
  0 reviewed/draft annotations. Reviewed endpoint/event support unavailable (counts 0,
  not an all-negative corpus). `python -m scripts.class_support` is the owner entry point.
- `python -m scripts.check_public_files` and `git hook run pre-commit`: pass, 0 blocked.
- Private integrity sweep: 100/100 source hashes match; frozen policy/grouping-code hashes
  match; 80/20 calls, 13/3 groups; no source/manifest/rubric/group changes. 308 private/probe
  paths checked, all ignored; 0 staged files and unchanged parent tracked-status hash.
  Real development/test session files are absent; test checked by existence only.
- No import was run against real data because no authorized proposal/permission record
  exists. New importer/review/history functionality was exercised on synthetic fixtures.

Files added: src/annotation_assistance.py, src/class_support.py, src/provider_config.py,
scripts/import_provisional.py, scripts/class_support.py, tests/test_acceleration.py,
.env.example, docs/ANNOTATION_ACCELERATION.md and docs/PHASE_1B_REPORT.md. Updated
src/annotations.py, scripts/annotate.py, src/annotation_ui.html, validate_annotations.py,
public-file guard/.gitignore, README, AGENTS/PRD/TRD and this log. No dependencies added.

**Phase 1B verdict: CONDITIONAL GO.** Infrastructure ready; actual assistance and reviewed
labels remain blocked/pending. Owner can start manual development review immediately.
Stopped before training, threshold tuning or final evaluation; no external APIs invoked.

Final human-completeness gate check: `python -m scripts.validate_annotations --partition
development --require-complete` exited 1 as expected with BATCH_COVERAGE_INCOMPLETE
(0/80 reviewed). Public guard after documentation: 36 candidates, 0 blocked. A final
contract scan caught and corrected the old Phase 4 local-adapter sentence in AGENTS.md;
the current phase sequence now explicitly requires the shared Groq/OpenRouter transport.


## Accelerated Phase 1B?4 revision, 2026-12-07

Owner explicitly authorized weak development supervision and sequential Phases 2?5.
Historical gates above are superseded. No hosted-data authorization was supplied.

Phase 1B: CONDITIONAL PASS. Preserved v1 rubric/partition/test records. Added v2 policy,
local exact-template proposals and targeted review queue in ignored results/private.
`python -m scripts.accelerate_development`: 80 calls / 13 groups, 75 templates,
75 weak representatives / 5 propagated proposals; 80 structurally valid, 0 human reviewed.
76 queued (representative/ambiguous); this conservative policy offers limited propagation.
Endpoint support (present/absent/ambiguous): agent 10/70/0, customer 15/65/0,
privacy 12/10/58. No labels are claimed to be independent gold.

Phase 2: CONDITIONAL PASS. Added src/detection.py pattern engine and temporal aggregation.
Synthetic regressions include speaker attribution, ordinary refusal, category-only
mentions, name-only checks, late verification, implicit thanks and same-turn ambiguity.
`python -m pytest -q`: 104 passed, 0 failed, 0 skipped (3.13s).

Phase 3: CONDITIONAL PASS. Added src/ml.py and scripts/train_models.py. Fixed train-only
word/character TF-IDF logistic models, threshold .5, seed 20261207; no tuning/CV claims.
All six targets have two classes. Positive/negative utterances: agent abuse 10/343,
customer abuse 28/242; request 5/71; response 5/61; acceptance 5/71;
disclosure 12/64. Privacy events use only 22 unambiguous development calls.
ML learns weak rule-generated targets; agreement is not independent validation.
`python -m scripts.train_models` in .venv saved private models/weak_tfidf_v2.joblib.
`.venv/Scripts/python -m pytest -q`: 108 passed, 0 failed/skipped (5.69s).
Initial user-site pip install failed (access denied); created workspace .venv and
installed required scikit-learn/joblib/pytest there successfully. No global changes.

Phase 4: IMPLEMENTED / LIVE EXECUTION BLOCKED. Added src/llm.py shared Groq/OpenRouter
sender, strict exact-payload permission gate, bounded context/response, timeout,
redirect rejection, structured evidence/chronology validation and explicit errors.
No fallback or local LLM. No API request was made. Provider/model/data authorization,
reviewed de-identification and credentials are not supplied. Synthetic mocked tests only.
`.venv/Scripts/python -m pytest -q`: 115 passed, 0 failed/skipped (3.82s).
`python -m scripts.validate_annotations --partition test --require-complete`: 20 complete,
0 ambiguity, no structural errors. This legacy output is coverage, not proof of manual
provenance; the owner states all test records had AI assistance. Preserve original bytes.

Phase 5: in progress. Detectors/prompt will be hash-frozen before loading test labels;
use existing test labels without development tuning. Report exploratory grouped holdout,
class support, exclusions, abstentions and unexecuted hosted method honestly.


### Phase 5 observed outcome and final verification

Phase 5: CONDITIONAL PASS for local comparison / BLOCKED for live hosted comparison.
`.venv/Scripts/python -m pytest -q` before evaluation: 117 passed, 0 failed/skipped
(6.21s). `.venv/Scripts/python -m scripts.evaluate`: exit 0; 100-call private findings,
20-call exploratory grouped holdout aggregates; 0 test structural errors. Detectors and
prompt hash frozen before test labels opened. Existing test labels/evidence unchanged.
Provenance correction records owner AI assistance; unknown tool/model/history remains
unknown. No test-derived tuning, model retraining, pattern/prompt selection or relabeling.

Test support positive/negative: agent 5/15, customer 0/20, privacy 3/17; 0 test ambiguity
or missing labels. Rules: agent TP5/TN15/FP0/FN0; customer TN20 (positive-class
precision/recall/F1 unavailable); privacy TP3 with 17 abstentions (only positives scored).
ML: agent TP0/TN15/FP0/FN5; customer TN20 with positive-class metrics unavailable;
privacy TP0/TN17/FP0/FN3. Rule privacy conditional F1=1 is not full-set performance.
Common rules/ML privacy subset is 3 calls; common-success metrics added by aggregation
of saved predictions only. All-three common subset is empty because LLM is unavailable.
ML failure on held-out positives and weak-label circularity preclude production claims.
Single-pass median latency: rules 0.137 ms; ML 13.515 ms (20 test calls, model load excluded).
No token cost measured, no external inference performed. Public aggregate report:
results/public/evaluation_v2.json; private findings: results/private/predictions_v2.json.

After evaluation only reporting, documentation, CLI and a synthetic-only LLM malformed-
label schema hardening changed; executed rule/ML engine hashes stayed frozen. Original
freeze retained, post-evaluation hardening recorded separately. No inference rerun.

Added scripts/analyze.py for usable local rules/ML inference with private output and safe
aggregate stdout. Synthetic smoke commands for both methods exited 0. Compileall exited 0.
Final regression (before final reporting-only patch): 121 passed, 0 failed/skipped (5.75s).
Public path guard: 52 candidates, 0 blocked. Integrity: 100 source hashes match, original
v1 policy hash matches, test session byte hash matches provenance sidecar; 318/318 private
source/artifact/probe paths ignored. Nothing staged, committed, pushed or deployed.
One integrity reporting command failed on Windows path separator lookup after all source,
policy, test and ignore checks passed; corrected to compare Path.name and reran safely.

Remaining: targeted owner review (76 candidates), stronger independent labels/fresh blind
benchmark, approved de-identification/destination/data and credentials for hosted inference.
App/deployment/PDF (Phases 6?7) were not part of this authorization and remain not started.
No claim of complete assignment submission or production readiness.

Final post-reporting regression: `.venv/Scripts/python -m pytest -q`: **121 passed, 0 failed/skipped in 5.18s**. Final public path guard: 52 candidates, 0 blocked.


## Annotation consistency audit A1 - 2026-12-07

Status: DIAGNOSTIC PASS; optimization, correction, retraining and deployment PAUSED at
owner request. Deliverable: docs/ANNOTATION_CONSISTENCY_AUDIT.md. Historical Phase 1B-5
results, annotations, rubrics and frozen 80/20 partition are preserved. This audit does
not adopt a new rubric or write corrected labels. The clarified same-turn convention
would require prospective v3 and any resulting evaluation would remain exploratory.

Read assignment contracts, progress, v1/v2 rubric, schemas/provenance, generator, rules,
ML training/inference, evaluation and tests before diagnostic work. Audited all 80
proposals locally with a private read-only runner. It writes only new audit diagnostics,
never training/model/annotation outputs. No external requests, credential reads or
raw/identifier/vocabulary output. No deployment work.

Exact development label support is unchanged: agent 10 present/70 absent/0 ambiguous;
customer 15/65/0; privacy 12/10/58. Events: VR63, response63, acceptance41, FD67.
Acceptance: 17 explicit/24 contextual. All 58 privacy ambiguities accounted for:
36 same-turn acceptance/FD (17 explicit/19 contextual; clear acceptance-before-FD match
positions), 19 missing recognized acknowledgement with FD, 3 missing acknowledgement
without selected FD. No short-response rejection in development and no timestamp
order/overlap defects in 63 traced verification sequences. Report includes all 13 groups.
The 3 no-FD cases require semantic FD review; unresolved verification alone is insufficient
for privacy ambiguity. Test abstentions: 12 short registered-city responses rejected,
5 missing recognized acknowledgement. Historical test event discrepancies are documented
only as diagnostic observations; no held-out wording was used for development corrections.

ML target reconstruction matches saved support exactly. No zero-vector training inputs
for any of six classifiers. Perfect saved-model training resubstitution is NOT grouped
validation. Event filtering discards all 58 ambiguous privacy calls, including VR58,
response58, acceptance36 and FD55. Verification training positives are only 5 per target
in one group; agent positives are 10 utterances in two groups. Frozen test ML predicts
no verification or FD events. Agent and FD diagnostic probabilities stay below .5;
aggregate lexical coverage supports a generalization failure rather than erased positive
predictions at aggregation. No threshold search or model fit was performed by the audit.
Existing regression tests fit only synthetic toy models; no corpus artifact was refitted.
Original grouped development CV remains unavailable; support/feasibility reported honestly.

Conditional accounting ONLY: recognizing clear same-turn ordering in the 36 calls,
with all other event selections held fixed, would yield privacy support 12/46/22,
58 usable calls / 8 groups, event positives VR41/response41/acceptance41/FD48.
No annotations were changed and no performance improvement is predicted.

Commands/outcomes:
- `.venv/Scripts/python -m pytest -q`: initial 121 passed, 0 failed/skipped in 7.04s;
  final after documentation guard update 121 passed, 0 failed/skipped in 5.77s.
- `.venv/Scripts/python results/private/annotation_consistency_audit_run.py`:
  exit 0; local all-call trace, support reconstruction, frozen-model diagnostics and
  10 independent synthetic convention probes. 4 align, 6 expose discrepancies;
  these are diagnostic probes, not a passing new regression suite. Final invocation
  redirected all aggregate stdout to a new private audit file.
- `python -m scripts.check_public_files`: 53 candidates, 0 blocked.
- SHA-256 before/after: 151 pre-existing protected files; only scripts/check_public_files.py
  changed for the new named public-document exception. All source calls, detectors,
  training code, models, original annotations/partition/rubrics/evaluation unchanged.
- Final privacy check: 325/325 source/private/artifact paths ignored. No staging,
  commits, pushes or deployment. Cached Git diff empty.

Public changes only: new aggregate audit report, this log, and its explicit .gitignore /
public-file-guard document exception. Private additions: read-only diagnostic runner,
aggregate diagnostics, per-call code-path mapping and integrity snapshots. All remain local.

Recommended next work (NOT executed): version the owner convention; align schema/state
machine and synthetic regressions; review development representatives/FD candidates;
use event-specific eligibility; then authorize a separate grouped development experiment.
Preserve original held-out records and obtain fresh independent labels for blind claims.
Stopped after the diagnostic audit as requested.


## Corrective implementation and exploratory evaluation v3 - 2026-12-07

Status: COMPLETE for authorized local corrective experiment; hosted LLM execution BLOCKED
on processing authorization. The owner accepted A1 and explicitly resumed corrections,
retraining and exploratory evaluation. No deployment or subsequent optimization authorized
by this run. Original v1/v2 rubrics/labels/models/results and the frozen split are retained.

Plan executed: read requirements/A1 and existing implementations; snapshot originals;
create versioned v3 rubric/validator/engines; correct all development calls; validate;
select/train models using development groups; align hosted prompt/validator without sending;
freeze corrected implementation/model/label hashes; run exploratory holdout; report results.

Annotation phase PASS (weak, not gold): `scripts.correct_annotations_v3` processed 80 calls /
13 groups; all structurally valid, 0 human-reviewed. All 36 same-turn cases become absent.
Of the other 22, 21 remain ambiguous with response+FD and missing acceptance; one has no
qualifying FD and is absent. The three no-selected-FD cases were investigated: 2 newly
selected FD, 1 no qualifying FD. No false claim that all 3 were confirmed missing disclosures.
Privacy support changes 12/10/58 -> 12/47/21 (present/absent/ambiguous); profanity call
support remains Agent10/70, Customer15/65. Events VR63/response62/acceptance41/FD69.
One uncertain response is excluded only from its own training target. Provenance preserves
original proposal references/snapshots and remains unreviewed local weak supervision.

Regex/validation phase PASS: added detection_v3/annotations_v3 separately, preserving v2.
Grounded character spans resolve acceptance/FD order; clear responses and both acceptance
kinds required; earlier violations survive. Same-turn multiple disclosures, missing/failed
acceptance, no FD, actual requests, request+FD and abusive threats have synthetic coverage.
132 regression tests passed in 7.40s after initial corrections; all 80 proposals reproduce
current corrected rules with no structural errors. No invented word timestamps.

ML phase CONDITIONAL: trained separate models/weak_tfidf_v3.joblib using event-specific
eligibility; word/character TF-IDF, numerical normalization, event dialogue context and
pooled-speaker profanity. Grid C=.1/1/10 x class weight None/balanced, 3 grouped development
folds; vectorizers fitted on training groups only, threshold fixed .5. No synthetic training
examples. Support positive/negative: pooled profanity38/585; VR63/290; response62/207 (1
uncertain excluded); acceptance41/312; FD69/284. All event models draw from 80 calls and
13 groups; positive groups VR9, response8, acceptance4, FD10 (old VR/response/acceptance1,
FD3). All training/validation artifacts use new names and refuse overwrite.

Selected C/weight and grouped utterance macro-F1: profanity .1/None .4843 (all 38 positives
missed), VR10/balanced .8530, response .1/balanced .9745, acceptance .1/balanced .5654,
FD .1/balanced .8625. No missing-class folds in real data; synthetic tests check explicit
unavailability. Additional 3-fold call-group validation (27/27/26 validation calls) uses
selected configurations, so non-nested selection optimism is disclosed. Weak endpoint
results: Agent accuracy .875, recall/F1 0; Customer accuracy .8125, recall/F1 0; privacy
scored21/59 binary eligible (21 ambiguous truth excluded), accuracy .5238, precision1,
recall .1667, F1 .2857, 38 abstentions. No independent-gold validation claim.

LLM phase IMPLEMENTED/LIVE BLOCKED: llm_v3 uses the original shared sender and exact
reviewed-payload permission gate. Updated prompt/output contracts include v3 spans,
acceptance kind and uncertain events. Mocked synthetic tests only; no external request,
credential discovery, local inference or model/runtime download.

Verification before holdout: 140 tests passed in 5.09s; a later 140-test run passed in
5.92s and compileall exited0. Adding 3 regressions produced one misplaced test assertion
(142 passed/1 failed in 5.18s); moved it back to its intended fixture. Final pre-holdout
run: 143 passed, 0 failed/skipped in 4.78s. No corpus-label/model change for that test fix.

Evaluation phase EXPLORATORY COMPLETE: `scripts.evaluate_v3` freezes all src modules,
v3 runner scripts, rubric, model, development labels, training summary and development
validation BEFORE opening test sources/labels. Saved separate freeze/predictions/evaluation.
All100 calls processed; no schema/inference errors. Original 20 test annotation bytes stay
unchanged. Existing labels remain owner AI-assisted; 5 of17 owner triples lack recognized
acceptance under v3. No post-test changes to detectors/model/configuration/labels.

Holdout actuals (same support Agent5/15, Customer0/20, Privacy3/17):
- Rules Agent TP5/TN15, accuracy/precision/recall/F1=1, coverage20/20; Customer TN20,
  positive precision/recall/F1 unavailable. Privacy TP3/TN12, scored15/20, 5 abstentions,
  conditional accuracy/P/R/F1=1. Old privacy scored3/20 with17 abstentions.
- ML Agent TN15/FN5, accuracy .75, recall/F1=0 (unchanged); Customer TN20 with positive
  metrics unavailable. Privacy FN3, scored3/20, 17 abstentions, accuracy/recall/F1=0;
  old privacy had TN17/FN3, scored20/20, accuracy .85 and recall/F1=0. No claimed ML gain.
- LLM all endpoints unavailable20/20; no metrics, hosted token cost or latency measured.
- Privacy common rules/ML success subset: only3 positive calls; all-three subset empty.
- V3 median/p95 latency ms: rules .3757/.5362; ML16.4827/20.3594 (20 calls, single pass,
  no warmup, excludes model load, includes v3 schema validation). V2 latency is not a
  controlled speed comparison because its timing excluded this validation.

Deliverable docs/CORRECTIVE_IMPLEMENTATION_REPORT.md contains support, limitations,
measured before/after results, architecture and reproducible commands. Public aggregate
results/public/evaluation_v3.json contains no raw IDs/evidence/vocabulary. README/PRD/TRD
point to the versioned workflow. Public-file guard/.gitignore explicitly allow only these
named aggregate documents/results. Final regression/privacy/integrity checks follow below.

Remaining: 21 development ambiguities, weak label quality/diversity, zero ML profanity
positive recall and low ML privacy coverage, no independent positive-customer test support,
non-nested weak development validation, legacy test rubric compatibility, and no hosted
processing permission. Stop after completing corrective evaluation; no deployment work.


### Final corrective verification

- `.venv/Scripts/python -m pytest -q`: **143 passed, 0 failed/skipped in 4.87s**.
- `python -m compileall -q src scripts tests`: exit0.
- `python -m scripts.check_public_files`: 66 candidates, 0 blocked.
- `v3_preservation_snapshot.json` comparison: 159 originals checked; only the explicitly
  updated public-document path guard differs. Original raw files, legacy engines/training,
  models, annotations, rubrics and original public/private evaluation results unchanged.
- All26 files in detector_freeze_v3.json match after evaluation. Frozen split:80/20 calls,
  13/3 groups. V3 privacy class groups present3/absent6/ambiguous4. Private prediction
  coverage100 calls; 336/336 checked source/private/model paths ignored. Cached diff empty.
- Final aggregate report updated with measured checks. No source/model/label/config changes
  after holdout execution; no metric-driven further tuning. No commits/pushes/deployment.

Corrective implementation/evaluation complete. Stopped here as requested. Remaining
blockers/limitations are explicit in docs/CORRECTIVE_IMPLEMENTATION_REPORT.md; further ML
improvement and hosted processing require separate work/authorization, not fabricated gains.


## Accepted v3 freeze and Phase 6 hosted runtime - 2026-12-07

Owner accepted v3 and prohibited further annotation/ML optimization. Accepted freeze
created at results/private/accepted_v3_freeze.json: 39 protected paths, based on the verified
26-file v3 evaluation freeze plus accepted model/annotation/evaluation/test artifacts.
No accepted source module, annotation, model, prompt, rubric or evaluation result modified.
No further retraining, threshold selection, weak-label generation or corpus evaluation.

Phase 6 status: IMPLEMENTATION READY / GENUINE INFERENCE BLOCKED by missing credentials
and model identifier. Private processing remains unauthorized, but owner explicitly allows
independent synthetic challenges, so privacy authorization does not block that synthetic
route. No need to request private-data permission merely to run synthetic inference.

Read AGENTS, current PRD/TRD requirements, v3 rubric, corrective report and existing LLM/
provider/evaluation code first. Checked only environment-variable presence. No LLM_API_KEY,
GROQ_API_KEY, OPENROUTER_API_KEY, LLM_MODEL, GROQ_MODEL or OPENROUTER_MODEL is present;
provider/base/enable variables are also unset. Never printed values or searched/read key
files. Missing environment credentials/model is the genuine stopping blocker.

Implemented new src/llm_runtime.py without changing frozen v3 files: configurable Groq
primary / OpenRouter alternative through one HTTPS sender, fixed standard destinations,
no redirects/provider switching, strict JSON Schema, model-catalog + readiness smoke,
all three endpoints and concise utterance-grounded explanations, existing v3 chronology/
role/evidence validation, bounded timeout1-60s/retries0-2, safe failure states, returned
usage and optional explicit-rate cost estimates. Invalid output never becomes a negative
or regex/ML result. No new dependencies. New runtime source is separate from frozen v3.

Provider support documentation consulted via public web only, never customer data:
https://console.groq.com/docs/structured-outputs (strict schema is model-specific),
https://console.groq.com/docs/api-reference and OpenRouter's official structured-output
source. A configured model's actual support remains UNVERIFIED until a real strict-schema
smoke succeeds. No model ID or price is guessed. Model metadata/request failures are explicit.

Added 12 independently authored synthetic challenges in src/synthetic_challenges.py and
scripts/run_llm_phase6.py. The runner has no private call path input. It binds synthetic
permissions to these exact authored payload hashes under the owner's synthetic instruction.
Real-data authorizations are never manufactured. Successful runs compare all methods only
on the same synthetic cases and report common-success subsets; details stay private.

Commands and actual outcomes:
- `.venv/Scripts/python -m pytest -q`: 158 passed, 0 failed/skipped in 6.29s.
- `.venv/Scripts/python -m scripts.run_llm_phase6`: preserved attempt01, blocked at
  MISSING_CREDENTIALS_OR_MODEL; completion attempts0, inference calls0, private uploads0,
  metrics/comparison null. .013ms is LOCAL PREFLIGHT time, not provider/model latency.
- Fixed only new runtime's blank-base default handling (template blank now uses selected
  standard provider endpoint); no frozen source/model/annotation changes.
- `.venv/Scripts/python -m pytest -q`: 158 passed, 0 failed/skipped in 9.31s.
- `.venv/Scripts/python -m scripts.run_llm_phase6 --attempt 2`: preserved attempt02,
  same missing-credential/model blocker, completion attempts0, inference calls0, no API
  requests, .015ms local preflight, unknown usage/unavailable cost, no inference metrics.
- Mocked tests are explicitly not live model results. They cover schema requirements,
  environment limits, missing keys/model, listed model/strict readiness, OpenRouter
  capabilities, speaker/evidence/explanation constraints, retry bounds, authentication,
  malformed/truncated output, timeouts, no fallback and secret-safe errors.

Deliverables: docs/LLM_PROVIDER_SETUP.md, docs/LLM_EVALUATION_REPORT.md and
COMPARATIVE_EVALUATION_REPORT.md; separate immutable public attempt01/02 status JSON;
README and .env.example updated with safe environment setup. All original evaluations
remain unchanged. No three-way performance comparison or model-supported capability is
claimed. Synthetic results will remain separate from real exploratory holdout metrics.

Streamlit implementation remains pending: owner conditioned it on completed LLM evaluation,
and the run is blocked before that completion. No app/deployment was implemented or claimed.
Next: configure key/model in the runner process locally (never paste keys into chat), enable
synthetic sending and run a fresh attempt3. No private transmission unless separately
explicitly authorized with reviewed de-identification. Stop here at this genuine blocker.
Final regression and integrity checks are recorded below.


Final Phase 6 checks: 159 passed, 0 failed/skipped in 6.79s; compileall exit0; public guard
75 candidates, 0 blocked. All39 accepted v3 files and all26 original v3 frozen files match;
159 prior protected artifacts checked, only the previously documented public-path utility
changed. All340/340 checked private/source/model paths ignored. No provider completion
or metadata requests occurred; missing config stopped both attempts before network access.
No staging, commit, push or deployment. Reports record blocked status, not fabricated LLM
results. Stop for missing credentials/model, with app work pending the user's LLM gate.


## Genuine Groq verification and Streamlit implementation - 2026-12-07

Status: APPLICATION IMPLEMENTED / LOCAL AND CLEAN-STAGING READINESS PASS. Genuine LLM
smoke verified; synthetic execution completed with explicit validation failures. Not a
production-quality LLM success claim. No private-data inference authorization supplied,
so private conversations sent0. No annotation/ML optimization or frozen-v3 artifact changes.

Read current requirements, v3/privacy contracts and hosted runtime before changes. Found
local .env with Groq key (values never printed), blank model and external flag false. The
owner explicitly selected openai/gpt-oss-20b for this synthetic run. Used process overrides
for model/enable, leaving the secret file unchanged. Added scoped dotenv loading (no
interpolation, process variables override); Streamlit server-side secrets are supported.
No credentials exposed in logs, repository or app. Private external checkbox cannot grant
processing authorization; no reviewed permission file was configured or manufactured.

Actual hosted sequence (all earlier files preserved):
- Attempt03: model missing/disabled preflight, 0 completion calls.
- Attempt04: metadata request HTTP403; 0 completion calls. A controlled metadata diagnostic
  with explicit User-Agent returned HTTP200 and listed the model. Fixed the new runtime's
  client identification; no endpoint, credential or security protection changed.
- Attempt05: genuine strict-schema smoke succeeded; first challenge failed because its
  explanations were empty. Rejected output preserved as a failure, not a negative result.
  A separate synthetic-only validation diagnostic also recorded received response/usage.
- Required nonempty explanations, bounded validation retries, safe machine error handling
  and Retry-After bounds. Attempt06 encountered RATE_LIMITED after 3 challenge calls;
  attempt07 stopped after 3 with a provider structured-request error. No fallback.
- Attempt08: all12 challenges attempted (30s pacing,0 retries);5 validated,7 rejected,
  returned37809 challenge tokens; list-price estimate .00946107 USD excluding smoke.
- Added deterministic exact-quote grounding in the NEW provider adapter, preserving frozen
  v3 validation/semantics. Attempt09: all12 attempted,2 validated,10 rejected with
  OUTPUT_VALIDATION_FAILED. This is lower validation coverage, not a claimed improvement.
  Valid cases: customer_insult and unverified_balance. Unsupported outputs remain unknown.
- Final smoke09 verified model catalog + actual strict JSON Schema:962.24ms,172 input +58
  output=230 tokens. Final challenges:23223 input +11507 completion=34730 tokens; median
  latency1785.47ms, excludes30s pacing. Final challenge estimate .00809043 USD, including
  that smoke .00814055 USD. Rates .17/.36 USD per million checked against Groq's official
  model table on2026-12-07. These are list estimates, not invoices or total project cost.

Synthetic versus real evaluation remain separate. Rules/ML use the exact same12 synthetic
samples as LLM. Final LLM scored2/12 abuse and2/11 binary privacy, conditional accuracy1,
10 failures overall; privacy expected ambiguity also failed and is not forced binary.
Common all-three subsets have2 samples per endpoint, no positive Agent example. No broad
production ranking follows. Full denominators, actual predictions, evidence/validation
outcomes, failures, usage and latency are in private attempt artifacts/public aggregates.
Updated LLM_EVALUATION_REPORT.md and COMPARATIVE_EVALUATION_REPORT.md preserve this history.
All original real holdout metrics and existing evaluation files remain unchanged.

Application: app.py and src/app_service.py implement native Streamlit Analyze/Evaluation/
Method-privacy tabs, synthetic and JSON inputs, 2MB/200 utterance bounds, task/method
selection, side-by-side comparisons, four result states, original snippets/IDs/timestamps,
verification sequences, provider/latency and LLM explanation/usage/cost display. Errors
are explicit and never method substitutions. No outbound call on startup/rerun; only
Analyze plus consent and server/payload authorization can invoke the LLM. New-input consent
resets, Clear removes results/rotates uploader, no disk/content logging/shared result cache.
Only hash-approved trusted model resources are cached. Public deployment warns against
sensitive uploads. .streamlit config disables telemetry, retains CORS/XSRF, bounds upload
and hides framework stack details. Models/keys/permission files remain ignored.

Commands and observed checks:
- Installed streamlit1.68.0 and python-dotenv1.2.4 in workspace .venv; pinned requirements.
  `pip check`: No broken requirements found. No global package changes.
- Initial regression:168 passed/4 setup errors (AppTest relative-file resolution); fixed
  absolute app path. App-only:11 passed/2 test API errors (session-state accessor); replaced
  with supported key lookup checks. These were test-harness issues, not claimed successes.
- Subsequent full runs:172 passed in10.24s;173 passed in9.63s; final pre-document checks
  173 passed,0 failed/skipped in11.87s. Final consent-reset test additionally toggles true
  before changing input; its final full-suite result is recorded below.
- `.venv/Scripts/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501`:
  server started successfully; actual local /_stcore/health returned HTTP200 / ok.
- `.venv/Scripts/python -m scripts.check_deployment` and `--attempt 2`: PASS. Staged only
  public app/source/config/requirements/aggregate reports in clean ignored directories.
  No .env, corpus, annotations or model packaged. Subprocess AppTest startup/regex pass;
  missing ML and unconsented LLM show Unavailable safely. Original probe outputs preserved.
- `python -m compileall -q app.py src scripts tests`: exit0.
- `python -m scripts.check_public_files`:89 candidates,0 blocked.
- Browser UI review attempted: no connected browser available; no screenshots claimed.
  AppTest covers actual widget flows, upload validation, comparisons, consent/reset,
  unavailable model/error states and safe deployment startup.

All39 accepted files and26 original v3 freeze files matched;159 prior protected artifacts
checked (only explicitly allowed public-path utility differs).458/458 checked private paths
ignored; local .env ignored. No changes to original models, regex, annotations, test labels,
partition, prompts or v3 evaluation results. No staged files/commits/push/deployment.

README, provider setup, comparison/LLM reports and DEPLOYMENT_READINESS.md updated. Local
app is at http://127.0.0.1:8501 (not a public deployed URL). Public hosting is conditional
on platform configuration and privately provisioned approved ML artifact/hash; absent
weights show ML Unavailable rather than retraining. Actual public deployment and final PDF
are outside this requested stopping point. LLM low validation coverage and ML low recall
remain explicit limitations. Stop after final app/readiness verification as requested.

Final full regression after consent-reset strengthening: **173 passed, 0 failed/skipped in 9.51s**. Final health HTTP200/ok and accepted39-file integrity check passed. Application server left running locally. Stopped at application implementation/deployment-readiness verification.

## Final bounded release-readiness phase — complete (2026-12-07)

One reliability candidate was implemented and frozen before a single independent synthetic
verification. No further annotation changes, training, model optimization or private API
processing occurred. Accepted39, original v3 detector26 and release candidate3 file hashes
all matched at final verification. Original partition, labels, models and prior evaluation
artifacts, including original2/12 synthetic results, remain unchanged.

Ten previously rejected synthetic cases were replayed once because original rejected
response bodies were not retained. Actual replay root causes:3 overrestrictive explanation
context references,1 cosmetic acceptance quote,2 wrong acceptance kinds,3 privacy/event
contradictions and1 wrong-speaker disclosure. No replay provider/schema or out-of-range-ID
errors occurred. These are replay findings, not reconstructed historical response causes.
Mechanical checks accept4 replay bodies without changing predictions and retain6 substantive
rejections. Release-r1 simplifies redundant metadata, derives references/ambiguity locally,
grounds the uniquely supplied acceptance phrase and uses bounded specific-error feedback.
The frozen semantic validator remains in force; there is no method fallback.

Genuine Groq openai/gpt-oss-20b readiness smoke passed strict structured output (2090.52ms,
230 tokens; estimated USD0.00005012). New independently constructed8-case verification:
4 validated,4 failed (2 generation errors,1 rate limit,1 final evidence/temporal rejection).
Original2/12 and new4/8 use different samples and are not a paired improvement estimate.
New observed usage:14901 input+8624 output=23525 tokens; observed-token estimate USD0.00563781,
excluding smoke and unobserved failed-request billing. Median1783.93ms,max6929.46ms excludes
30-second scheduling gaps. Actual records/retries are private; public results are aggregate.
The expected ambiguous synthetic case failed inference; no ambiguity accuracy is invented.

Application acceptance tests exercise demos, valid/invalid upload handling, all methods,
side-by-side evidence/timestamps, consent reset, missing credentials, provider failure,
Ambiguous/Unavailable states and separate aggregate evaluation views. Provider UI tests
are mocked; genuine hosted verification is separately reported above. No browser was
available for screenshot QA; no visual application-browser claim is made.

Observed commands/results:
- .venv/Scripts/python -m pytest -q:181 passed,0 failed/skipped in14.54s (final repeat;
  preceding full run181 passed in13.27s).
- python -m scripts.check_deployment --attempt 3:PASS clean public-only staged Streamlit
  startup, synthetic rules and missing-model/unconsented-LLM handling.
- python -m scripts.check_public_files:104 candidates,0 blocked before final archive.
- python -m pip check:no broken requirements.
- python -m compileall -q app.py src scripts tests:exit0.
- Local /_stcore/health:HTTP200 at final verification.
- scripts.build_technical_report:5 pages;0 blocks outside page bounds;all5 final PNGs
  visually reviewed. Poppler unavailable; PyMuPDF rendering used instead.

PDF tooling is separate in requirements-report.txt. An initially resolved newer PyMuPDF
pulled layout/ONNX extras; these newly installed extras were removed and PyMuPDF1.26.7
pinned without dependencies. No local model download/inference was performed.

Both privately trained joblib artifacts require owner distribution approval; app needs
only v3(867045 bytes), not legacy v2(506941 bytes). Learned vocabulary may contain private
phrases despite v3 having zero digit-containing word features. Neither artifact/vocabulary
is published. Docker context excludes private contents, uses non-root runtime and approved
read-only hash-checked model provisioning. Docker daemon/config access was denied; no build
or public deployment is claimed. Public three-engine parity remains conditional on approved
v3 provisioning. Exact instructions/variables are in docs/DEPLOYMENT_READINESS.md.

Final deliverables:docs/RELEASE_READINESS_REPORT.md,docs/TECHNICAL_REPORT.md,
output/pdf/technical_report.pdf, public aggregate release verification/content audit,
source-only submission archive, updated README/LLM/comparison/deployment documentation.
The archive audit excludes private data, annotations, models, credentials and private results;
known secret values and public JSON fields are checked, not exhaustive DLP certification.
No commit, push, public deployment or private-data transmission. Stop after this bounded
release-readiness phase; low ML recall,50% LLM validation coverage and provisioning/build
limitations remain explicit negative findings.

## Phase 8 detection performance improvement - 2026-12-07

Status: IMPLEMENTED AND MEASURED. Phase 8 used separate versioned modules and
synthetic experiments; the complete v3 baseline and original holdout artifacts
remain unchanged.

### Phase 8A-8B

- Audited frozen v3 TP/TN/FP/FN, coverage and implementation roots.
- Added `src/detection_phase8.py` with masked profanity, targeted insult, threat,
  abusive expression and expanded material-financial patterns.
- Added 60 independently authored synthetic cases: 35 development / 25 evaluation.
  Benchmark SHA-256: `0de89dffef9bd01230d4e064a4b4767b949c6eeb58d76c17db509d3b5ff3166c`.
- Phase 8 synthetic rules improved agent recall from 0.333 to 0.667 and customer
  recall from 0.000 to 0.500. Privacy synthetic F1 remained 0.875 at 92% coverage.

### Phase 8C

- Installed sentence-transformers 5.1.2 and torch locally; loaded
  `all-MiniLM-L6-v2` with `local_files_only=True`.
- Trained separate logistic embedding event/call experiments from development weak
  labels only. Synthetic privacy recall was 0.000; original holdout agent/privacy
  recall remained 0.000 and customer predictions produced 5 false positives.
- Installed and loaded Detoxify 0.5.2. Threshold 0.75 was selected only on synthetic
  development. Synthetic agent recall/F1 1.000/0.857; synthetic customer recall/F1
  0.500/0.667. On the unchanged real holdout, agent recall/F1 1.000/1.000 and
  customer had no positive test support. This remains an experimental candidate,
  not a fresh independent-gold result.
- No private conversations were sent to external embedding or toxicity services.

### Phase 8D-8F

- Ran release-r1 Groq `openai/gpt-oss-20b` on all 25 synthetic evaluation cases.
  Private calls sent: 0. Valid coverage: agent 64%, customer 64%, privacy 61%.
- Agent scored metrics: accuracy0.9375 precision1 recall0.6667 F1.8000.
  Customer: accuracy1 precision1 recall1 F1 1. Privacy: accuracy0.9286 precision1
  recall0.5000 F1.6667. Nine cases remained provider/validation unavailable.
- Added public Phase 8 aggregate reports and private prediction artifacts.
  Existing v3 real holdout, labels, partition and v3 model artifacts remain unchanged.

### Phase 8G-9 status

- Added `Regex (Phase 8)` as a separate app option; compare-all retains only the
  three mandatory approaches. Added Phase 8 benchmark reporting to Streamlit.
- Final regression: 188 passed, 0 failed/skipped in 13.44s.
- Public guard, PDF, release archive and deployment smoke remain to be refreshed.
- Remaining blockers: private-data LLM authorization, independent human benchmark,
  public hosting access and approved provisioned learned artifacts.

## Phase 0 verification rerun - 2026-12-07

Status: CONDITIONAL GO; no new annotations, training, external inference or edits to source calls.
Reran `python -m scripts.inspect_dataset --source loan-collection-conversational-data` through
the workspace `.venv`. It confirmed 100/100 schema-valid JSON calls, 790 utterances,
455 Agent and 335 Customer utterances, and 0 structural issue calls.

Aggregate audit findings remain unchanged: 0 malformed/duplicate-ID calls, 16 provisional
similarity groups, 396 near-duplicate pairs, 15 multi-call groups, 0 Devanagari or
other-script calls, 77 identity-context cues and 100 financial-context cues. The corpus
SHA-256 aggregate is `76825ef29f31e5969a56fc78daae6a5bb9fb88587e466fd515e61cfdce73d800`.
No raw utterance text or private values were printed.

Repository-only status with a scoped safe-directory override showed no tracked project files
and all existing project changes untracked. No staging, commit, reset, deletion or publication
occurred. The project already contains later-phase artifacts; this verification does not imply
authorization to change or replace any frozen baseline/experimental artifact.

Phase 0 gate remains the 80/20 whole-group split proposal, owner-reviewed labels and a
freeze of rubric/provenance before method tuning. The existing repository is preserved.


## Phase 10 - targeted detection reliability and completion (2026-12-08)

Status: measured experiments complete; final local export/release verification in progress.
Continued the existing Phase8-9/partial Phase10 workspace, without restarting corpus prep.
Original annotations, partition, trained models, prompts and previous prediction/evaluation
files remain preserved. Shared src/evaluation.py is the intentional F1/coverage accounting
correction; its original bytes were recovered from the original submission ZIP and verified
against accepted_v3_freeze. All other39-file/26-file freeze entries match; all3 release-r1
candidate hashes match. Do not claim every source hash is unchanged when this helper differs.
A418-file completion snapshot preserves entry-state fingerprints. Historical report bytes
are retained under results/private/phase10_previous_docs and the prior PDF/ZIP are untouched.

Actual artifact audit confirmed prior LLM privacy9 positives,TP1,FN1,7 unscored: conditional
recall50%, end-to-end positive detection11.1%. Direct F1 arithmetic now returns0 with zero TP
and FP+FN>0, while undefined precision remains null. Coverage, ambiguous abstentions,
provider and validation failures remain separate; common-success subsets are exported.

The frozen new benchmark has40 synthetic development/85 evaluation conversations, AI-authored
expectations without independent human-review attestations. Evaluation support: Agent20+/65-,
Customer22+/63-, Privacy20+/60-/5 ambiguous. No exact utterance overlap is tested across splits.
Original25-case benchmark remains unchanged. No private source/held-out vocabulary used for
new synthetic prompt, threshold or model selection; all claims remain exploratory.

Development-selected Detoxify toxicity-only0.5 beats no combination profile on development;
original max-score0.75 retained. Frozen synthetic evaluation: Agent TP19/TN65/FP0/FN1,
F1.9744; Customer TP18/TN63/FP0/FN4,F1.9000. Baseline0.75 customer FN5,F1.8718.
Local DeBERTa-small NLI, pinned revision fa2804872c3b4bd748f38c0185cc85775361e735,
Apache2.0 per official model card,567605820 weight bytes: privacy TP18/TN49/FP11/FN2,
recall.9,F1.7347. Development TP8/TN27/FP3/FN2,F1.7619. Thresholds0.8 verification/failure,
0.65 disclosure,0.5 generic. No embedding architecture retuning. NLI selected as the genuine
ML privacy candidate for positive recall, with explicit false-positive/human-review limits.

Groq20b versus OpenRouter GPT4.1-mini and combined/split extraction were compared on40
development synthetics in preserved artifacts. Split selected: semantic extraction per task,
Python derives labels/chronology. Frozen85-case evaluation: profanity85/85 valid; Agent F1=1,
Customer FN5,F1.8718. Privacy first-pass73/85,final74/85,12 feedback retries,11 final validation
failures,0 provider failures;67/80 binary coverage,2 binary abstentions. TP8/TN55/FP2/FN2,
conditional P/R/F1=.8, end-to-end8/20=.4. Ten positive references unscored. Attempt-level
codes21 acceptance-text validation failures and2 quote/role failures; substantive checks remain.
Usage71950 input+7086 output=79036 tokens, estimate USD.0401176 excluding development/smoke.
Recorded retry-case experiment latency double-counts provider elapsed time on validation
exceptions; reported conservatively, not unbiased wall time. The application copy fixes that
accounting without rerunning or modifying frozen predictions/prompts.

Additional genuine status-only strict-output smoke on2026-12-08:OpenRouter GPT4.1-mini,
55 observed tokens,1667.4685ms, estimated USD.0000292. No conversation/customer payload.
Private externally processed calls remain0. Groq still supported; no automatic provider switch.

Optional hybrid separately replayed on existing genuine outputs, development-defined
agreement/escalation policy: Agent F1=1,Customer F1=.9,Privacy TP13/TN55/FP2/FN2 with8 binary
abstentions,F1=.8667,end-to-end.65. Ten unresolved calls require review. Routing replay is
not a measured live routed deployment or a substitute for standalone methods.

App adds explicit selected Phase10 ML/splitLLM options and comparison, retains baseline
comparison and separates balanced aggregate results. Provider/task failures remain visible;
no fallback to another method. Selected ML is cached, local and uses only pretrained public
weights, without requiring private fitted joblibs. Provisioning smoke caught generic BERT
config2-label versus Detoxify6-label mismatch; loader now uses checkpoint-compatible config.
Selected model errors including RuntimeError are safe unavailable states. One stalled duplicate
local process was stopped with approved escalation after normal process control was denied.
Bounded export uses2 CPU threads, local-only models and saved per-call checkpoints. Standalone
views reuse the exact already-computed selected component outputs; no redundant second NLI
forward pass, no inferred labels. Component latency is null when not isolated. Initial failed
attempt logs and partial files are private and retained, not represented as successful exports.

Verification already observed:
- python -m pytest -q:214 passed,0 failed/skipped,in28.96s.
- Targeted app/metric/selection tests:25 passed in31.07s before added final selected UI tests.
- python -m scripts.check_deployment --attempt10:PASS clean public-only Streamlit startup,
  synthetic regex,missing-model handling,missing-consent handling; no keys/private artifacts.
- pip check:no broken requirements;compileall app.py/src/scripts/tests:exit0.
- Public path guard before final archive:146 candidates,0 blocked.
- Versioned Phase10 PDF rendered locally with PyMuPDF (Poppler unavailable);4 pages,
  0 out-of-page blocks. Final visual check follows final aggregate export update.

Native Python deployment instructions are prepared; Docker is optional. Public pretrained
weights exceed1GB combined; model-only versus process memory is distinguished. V2/v3 private
TF-IDF and Phase8 embedding artifacts require owner approval and remain excluded. Public
repository/deployed URL are genuine outstanding requirements: no hosting/account/publication
target is configured, and no link is invented. Original-dataset LLM requirement remains
incomplete because no processing authorization/de-identification approval exists.


Final post-messaging regression:214 passed,0 failed/skipped in53.62s. Durable pre-existing
artifact integrity check:118 policy/data/model/evaluation files matched entry hashes (temporary
pytest outputs excluded). Earlier raw count311 included regenerated pytest fixtures;7 temporary
fixture differences were not durable corpus/artifact changes. This was verified before release.


## Completed private full-corpus export and operational limits

All100 source-hash-validated calls have complete private positive/negative/ambiguous/unavailable
Call ID lists and evidence for v3 Regex, Phase8 Regex, v3 TF-IDF, Phase8 embedding, selected ML,
selected Detoxify and selected NLI views. LLM remains explicitly unavailable for all100 calls
because private external processing is unauthorized. Every method/endpoint state list partitions
all100 IDs; selected combined and standalone NLI privacy labels agree. Files remain private at
results/private/phase10_full_corpus_v2.json; only aggregate counts/timing are public in
results/public/phase10_full_corpus_summary_v2.json. No accuracy is inferred from this export.

Selected ML operational predictions: Agent15 positive/85 negative, Customer15/85, Privacy91
positive/3 negative/6 ambiguous. The91% privacy alert rate is a strong domain over-alerting
concern; it is not observed violation prevalence or new gold-label accuracy. No threshold was
changed in response. Synthetic NLI recall is not evidence of reliable real-corpus compliance.

Full-corpus observed selected-ML median8430.99ms,p95=16876.06ms; first call including model
load9216.25ms. Two recorded multi-minute/hour timing outliers (2628423.78ms and10819688.39ms)
make the all-inclusive serial throughput0.006975 calls/s unrepresentative of warmed inference.
Their exact scheduler/suspension cause was not established, and they were not silently deleted.
The public summary retains all-inclusive measurements. Regex median0.363ms,p95=1.007ms;
TF-IDF26.27/82.63ms; embedding453.62/1347.11ms. Isolated selected component timings cover only
the first10 calls (Detoxify448.18/940.01ms; NLI5380.53/8113.18ms); later standalone views reuse
the same genuine component results with null component latency. End-process working set778.8MiB,
peak1285.4MiB,private commit1768.5MiB are observations of this combined process, not model-only
allocation. Resumed execution/host contention make these operational observations, not an SLA.

Final Cloud-entrypoint regression:216 passed,0 failed/skipped in34.15s. Public model setup is
explicitly enabled only by an operator setting. No private artifact is downloaded or published.
The owner selected Streamlit Community Cloud and supplied HChandramania/fatakpay-assignment.
Network-enabled GitHub authentication resolved the earlier restricted-context access failure;
the target repository is private and empty. Its visibility is preserved. Streamlit publication
still requires authenticated Cloud deployment and an actual hosted health/inference smoke test.

Full-corpus export printed complete100-call summary and passed independent content/state integrity checks. PowerShell reported exit1 with native stderr diagnostic warnings; this is recorded rather than hidden. Output artifacts themselves contain100 completed calls and0 private external requests.


Phase10 completion:100/100 calls exported and independently verified; every method/endpoint
state list partitions100 IDs and selected/standalone NLI privacy labels agree. Private
externally processed calls0. All216 final regression tests pass; exact final repeat timing
is in results/private/phase10_regression_submission.txt. Source publication to the owner-specified
private repository HChandramania/fatakpay-assignment/main succeeded. Visibility was preserved.
Only fail-closed audited paths were copied to an isolated publication checkout. Added
.gitattributes to preserve exact PDF/ZIP/policy bytes; repository blobs were checked against
local originals. Root workspace Git history/index was not reset or committed.

Community Cloud remains genuinely blocked:browser inventory empty and createBrowserTab(iab)
returned unavailable. No UI authentication/deployment or hosted health check could run. Exact
repo/branch/cloud_app.py entrypoint and secret/model provisioning instructions are documented.
Private-dataset LLM processing also remains unauthorized. No other optimization is initiated.

Final full regression timing:216 passed,0 failed/skipped in18.18s.


## Final reproducibility verification

Workspace regression:216 passed,0 failed/skipped in25.37s. A separate source-only checkout,
with no private corpus, credentials or fitted models, passed216 tests in25.50s using the
existing dependency environment (not a fresh OS/package installation). Initial source-only
runs exposed a missing pytest scratch parent and two UI assertions assuming private weights;
these were corrected without changing inference. One concurrent workspace run had215 passes
and a Windows10053 loopback socket abort in the historical annotation UI test; the subsequent
serial full run passed. All these actual outcomes are retained in private logs.

On the five separately excluded ambiguous privacy references, Phase8 Regex returned3 ambiguous
and2 absent; NLI returned0 ambiguous (3 present/2 absent); split LLM returned2 ambiguous,
2 present and1 absent. These are authored-reference agreement counts, not independent human
adjudication. NLI's failure to retain ambiguity on this subset materially limits production use.

The final private export is results/private/phase10_full_corpus_final.json. It derives from
the preserved v2 export by clearing evidence/events for unsupported standalone component
endpoints only. All classifications and per-state Call ID lists remain identical; no inference,
annotation or threshold changed. Component outputs are never represented as another method.

Final release status:pass for feasible local implementation/evaluation/publication;conditional for actual Streamlit Cloud deployment and private-dataset LLM authorization. Prior artifacts remain preserved.


Final artifact verification:versioned Phase10 PDF6 pages,all rendered,0 out-of-page blocks;
all pages visually inspected (final updated pages5-6 rechecked). Original PDF/ZIP remain
unchanged. New source archive is audited for known credentials, forbidden private/model paths
and public JSON row fields; no findings. Exact byte-preserving Git attributes are included.
Private completion freeze records13 implementation/benchmark/evaluation/export hashes and is
explicitly a completion freeze, not fabricated pre-evaluation attestation. Stop after final
package synchronization/publication; no additional model/annotation/prompt optimization.


## Streamlit Community Cloud deployment preparation - 2026-12-08

Status:PASS for source preparation, clean Linux verification and synthetic inference;
CONDITIONAL for actual hosted quota/URL verification. No previous phase restarted and no
model experiment, threshold change, annotation correction or evaluation rewrite occurred.

Verified entrypoint cloud_app.py; choose Python3.13 in Cloud Advanced settings. Exact
production pins and Linux wheels checked against PyPI/PyTorch. Linux explicitly uses
PyTorch2.15.0+cpu; CUDA/NVIDIA and rejected sentence-transformer packages are absent.
Test/historical tooling is separate in requirements-dev.txt. Native bool/number TOML
Secrets are normalized; Cloud forces private hosted processing off even if misconfigured.

Provisioning downloads fixed public resources only on authorized ML demand. Page startup
loads no classifiers. Detoxify and NLI each have one st.cache_resource entry. Task-specific
ML requests skip the other model. The six-label offline Detoxify loader uses the original
prediction method; its scores matched the old loader exactly (maximum absolute delta0.0)
on the synthetic deployment parity check. NLI revision/hypotheses and both model thresholds
are unchanged. No required selected resource relies on a local owner cache, Windows path,
private joblib or corpus. Cloud standard approach choices map to the selected engines;
native baseline tooling remains available. No required method silently falls back.

Actual verification:
- Full regression222 passed,0 failed/skipped in28.33s.
- Final Cloud/Secrets checks8 passed in11.46s (earlier targeted12 passed in9.64s).
- compileall app.py/cloud_app.py/src/scripts/tests passed.
- Clean Debian Bookworm/Python3.13.18 image installed production dependencies; pip check
  passed.64 audited runtime source files, no .env/private data/joblibs/model caches copied.
- Source-only UI startup1.880s,no Torch import and0 model files written before analysis.
- Actual Streamlit HTTP health from cloud_app.py returned200/ok.
- Fresh public-model download/load/first-ML189.964s in4GiB; process peak RSS1304.16MiB.
- Cached-resource run passed at2GiB (captured subprocess exit0), peak RSS1271.11MiB,
  first ML9.169s including construction, same-process cached ML1.054s. Cache identities match.
- Regex,selected ML and genuine split OpenRouter GPT4.1-mini all returned absent Agent/
  Customer profanity and present privacy on one exact built-in synthetic fixture.
- Live LLM2 first-attempt validated task requests,3.296s combined,716 input+61 output=
  777 observed tokens, estimated USD.000384 at configured rates. Private external calls0.
- No-consent and modified-upload blocks verified; no rejected model imported/loaded.
-33 protected report/evaluation/prompt/detection files match entry hashes; thresholds and
  profanity aggregation AST also match. Frozen PDFs/archives were not regenerated.

Initial harness relative-path failure was corrected before inference. A parity-check
list subtraction mistake was corrected to compare NumPy arrays; no predictor changed.
PowerShell reports native stderr warnings as errors in the live wrapper despite complete
successful result JSON; the later captured subprocess returned0. These are not provider
fallbacks or fabricated classification results.

Resource observations are smoke results, not new benchmark/SLA claims. Streamlit documents
variable690MB-2.7GB memory quotas; the lower quota is below measured all-endpoint ML needs.
Fresh provisioning under2GiB, long/concurrent workloads and an actual Cloud deployed URL
remain unverified. Docker was used for Linux verification only, not required for deployment.
Exact current instructions:docs/STREAMLIT_DEPLOYMENT.md and .streamlit/secrets.toml.example.
README remains project-focused. Deployment-specific fixes are prepared for commit/push.

Deployment source commit8855db5 was pushed to origin/main and its remote hash verified.
Verification environments are explicit:222-test Windows regression; separate genuine
Linux source-only startup/inference and2GiB cached-resource smoke. No full Linux regression
suite is claimed. Deployment documentation clarifies this distinction.
