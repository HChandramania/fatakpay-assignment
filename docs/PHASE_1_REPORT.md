# Phase 1 infrastructure report

Date: 2026-12-07 (Asia/Calcutta). **Infrastructure verdict: GO for human annotation.**
Phase 1 gold-data completion is pending: **0/100 conversations human-reviewed**.
No real endpoint/event labels, detector outputs or accuracy claims were generated.

## Scope and final rubric

AGENTS.md, PRD.md, TRD.md, original assignment, DATASET_AUDIT.md and PROGRESS.md were
reread before implementation. Source calls remain local and unchanged. No downloads,
external services, hosted LLM requests, detection engines or training were used.

ANNOTATION_GUIDELINES.md v1 defines independent Agent/Customer profanity and abuse labels,
contextual insults and abusive threats, frustration/benign-language exclusions, quotation
and negation decisions, meaningful verification request/response/Agent-acceptance events,
customer-specific Agent financial disclosures and chronological assignment violations.
Name-only confirmation and questions alone do not establish completion. Unanswered,
failed or incomplete checks remain unverified. Customer-only disclosure is not an Agent
violation; Agent repetition/affirmation is a separate disclosure. Later verification does
not erase earlier disclosure. Same-turn/overlapping completion and disclosure require
ambiguity review. A definite earlier violation can establish Present despite a separate
ambiguous event. Ambiguous endpoints need notes and remain excluded from binary scoring.
The rubric is assignment-specific, not a legal/regulatory or authentication determination.

The rubric's label semantics and hash are frozen in the private manifest. Its reference
to per-accepted-command autosave means per-validated edit in the final browser utility;
there is no terminal transcript interface. The README describes final operational behavior.
There has been no human pilot or owner adjudication yet; human completion explicitly
attests use of v1. Any substantive rubric change requires versioned owner review and
reannotation impact assessment before tuning, not silent edits.

## Similarity-group findings and frozen strategy

All 4,950 pairs and all 16 provisional groups were reviewed programmatically without
labels or predictions. This is structural similarity validation, not human semantic
annotation or proof of duplicate recordings.

Retain Phase 0 method, version similarity-v1: NFKC, casefold and whitespace-normalized
joined utterance text; length ratio >=0.90 and character SequenceMatcher ratio >=0.90,
autojunk disabled. Add exact normalized speaker/text matches and form undirected connected
components. Timestamps do not define duplicate content. Normalization for grouping does
not modify the source or annotation evidence. Both thresholds were retained, not optimized.

| Diagnostic | Observed result |
|---|---:|
| Qualifying near-duplicate edges | 396 |
| Frozen groups | 16 |
| Minimum within-group full similarity | 0.9063 |
| Maximum cross-group full similarity | 0.6222 |
| Within-group pairs below 0.90 (chaining check) | 0 |
| Original edges below 0.90 after removing first two turns | 4 |
| Original edges below 0.80 after removing first two turns | 0 |
| Cross-group pairs >=0.90 after removing first two turns | 0 |
| Cross-group pairs >=0.90 after numeric normalization | 0 |
| Repeated exact speaker/utterance types | 103 |
| Maximum occurrences of one exact speaker/utterance type | 29 |

Groups contain 17, 12, 11, 9, 8, seven groups of 5, 3, 2, 2 and 1 calls. All 396 edges
are within complete pairwise-similar groups; connected-component chaining does not add
below-threshold within-group pairs here. Removing two opening turns tests sensitivity
to greetings/initial confirmation without building a task lexicon. Replacing digit runs
with a neutral placeholder tests sensitivity to variable numbers without exporting values.
Neither diagnostic is used to relabel or tune groups. Generic utterances recur, but high
body similarity and the wide cross-group gap support repeated-script groups rather than
greetings alone. Shared collection terminology can still cross groups; this is not an
independent real-world customer sample. Unrecognized paraphrases/name variants may remain.
Never inherit endpoint labels within a similarity group; small edits can change meaning.

Private group diagnostics include scores and pair indexes only. The final private manifest
binds source hashes, grouping implementation hash/version, policy hash and membership.
Re-running preparation verifies the existing freeze and refuses changed policy or sources.
No automatic repartitioning is provided.

## Frozen evaluation partition

| Partition | Calls | Groups |
|---|---:|---:|
| Development | 80 | 13 |
| Held-out test | 20 | 3 |
| Total | 100 | 16 |

Call overlap: 0. Similarity-group overlap: 0. Seed: 20261207. Deterministic subset-sum
chooses whole groups nearest the target 20 test calls, then nearest 20% of groups; a
SHA-256 ordering of seed/group fingerprints breaks ties. No labels enter this decision.
All 100 source hashes match the original audit inventory. Class support remains unknown.
Only three independent test groups give limited effective sample size and wide uncertainty.

Any later class-support-based change requires explicit documented owner approval before
ANY rule, prompt or model development/evaluation. Preserve v1; create a versioned new
manifest with reason, reviewed support, old/new fingerprints, algorithm and seed. Never
resplit on model errors or metrics. Fit vectorizers/features on development only; use
reviewed test labels only after configurations are frozen. Compare common eligible calls,
report endpoint-wise exclusions and coverage, class support and TP/TN/FP/FN as well as
accuracy, precision, recall and F1. Missing classes or incomplete review constrain claims.

## Local annotation utility

Launch: `python -m scripts.annotate --partition development --reviewer OWNER`.
Use `--partition test` explicitly for the held-out queue. No raw transcript is printed.
The browser UI is served only from 127.0.0.1 on a random port with an unguessable session
path, exact Host/Origin checks, no-store headers, a restrictive CSP and no request logs,
external assets, telemetry or third-party dependencies. All display uses textContent,
not interpreted transcript HTML. A standard-library local listener is the minimal necessary
UI transport: Streamlit and Tkinter are unavailable, and terminal content would violate
the no-raw-console policy. This is not a production backend or the submission Streamlit app.

One conversation is shown with original IDs, roles, times and text. Role-constrained
checkboxes select endpoint evidence, verification requests/responses, financial disclosure
and ambiguous events. Three explicit label selectors default to Unlabeled. The reviewer
enters successful request/response/completion triples and notes. Controls provide Previous,
Next, Go, First unfinished, completion counts, autosave, resume, complete review and
validated partial/full-partition JSON export. Invalid edits show safe codes and block
navigation until corrected; a partial input is not yet saved. Completion requires an
explicit human attestation; subsequent edits invalidate prior review status.

Records bind call/source/group/partition/manifest/policy identity, reviewer alias, origin,
update/review timestamps, all-utterances review and status. Validation enforces roles,
original ID ranges, endpoint/evidence consistency, response/completion chronology,
Agent disclosure evidence, same-turn ambiguity, missing coverage and provenance. These
checks inspect human-selected events only: they do not read text to generate target labels.
Atomic replacement and an exclusive partition-session lock protect saving. Stores and
exports live only in ignored private directories; complete exports retain ambiguity.
No human identity authentication is claimed; provenance is explicit self-attestation.

## Workload and human gate

Target all 100 calls / 790 utterances. Budget **60-90 minutes for a first exhaustive review
plus 15-30 minutes for ambiguities/adjudication** (75-120 minutes total). This is an estimate,
not a measured speed. Reassess after the human reviews the first 10 development calls.
An independent second reviewer is desirable but not arranged. If the deadline prevents
full review, distinguish reviewed subsets and exclude unreviewed/ambiguous endpoints;
never fill missing labels with detector predictions or treat them as absent.

Current aggregate coverage is 0/80 development and 0/20 test; no real session/label files
have been created. `python -m scripts.validate_annotations` passes structural readiness;
`--require-complete` exits 1 with BATCH_COVERAGE_INCOMPLETE for both queues, as intended.
Test labels cannot be frozen until humans actually create and review them.

## Verification and privacy

Final `python -m pytest -q`: **66 passed, 0 failed, 0 errors, 0 skipped**. All original
16 tests remain unchanged and pass; 50 new synthetic cases cover annotation shape,
identity/provenance, roles/evidence, chronology/late and incomplete verification,
same-turn ambiguity, persistence/resume, concurrent writers, full/partial export,
normalization/grouping, deterministic partitions, overlap rejection, source hashes,
policy drift and loopback HTTP/privacy boundaries. No real records were labeled by tests.
`python -m compileall -q src scripts tests` and extracted UI JavaScript `node --check`
passed. Synthetic UI controller and HTTP flow were tested; no human browser usability
session or visual screenshot review has been performed.

The dedicated project Git root is verified. Fail-closed ignore rules permit only named
public documentation/config, Python source and the single synthetic JSON fixture. All
100 source files and every existing generated private file checked were ignored, as were
private-copy/secret probes. Public candidate path guard reported 0 blocked paths. A local
pre-commit hook is configured and executes; it rejects forbidden staged paths, including
force-added private files. Hooks can be intentionally bypassed, so future staged-content
review remains required. No files were staged/tracked, no commits/remotes were created.
The parent repository's tracked-status fingerprint is unchanged; no parent files were
staged, committed, deleted or edited. No global Git settings were modified.

## Remaining blockers and verdict

Infrastructure is ready: **GO at the human annotation gate**. The reviewed evaluation
set itself remains **pending**, not complete. Human annotation, rubric adjudication,
class-support assessment and final label freeze must precede detector development.
The small number of independent test groups, uncertain class support, no human pilot and
no second reviewer constrain later claims. Local LLM feasibility and public hosting remain
future-phase risks, untouched here. Stop now; do not proceed to engines, training or APIs.
