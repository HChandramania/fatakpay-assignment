# Phase 1B report

Date: 2026-12-07 (Asia/Calcutta). **Verdict: CONDITIONAL GO.** Import/review/support
infrastructure is ready; actual suggestion generation and human annotation remain pending.
No training, threshold tuning, detector development or final evaluation was performed.

## Architectural decision

AGENTS.md, PRD.md, TRD.md and PROGRESS.md now record Groq as primary, OpenRouter as
alternative, and a shared OpenAI-compatible transport contract. Provider, model, HTTPS
base URL and credentials are configurable through ProviderConfig and the documented
LLM_* environment fields; .env.example has no credentials. Credential repr is suppressed.
The transport Protocol is an interface only: no sender, API request or LLM inference
engine has been implemented/executed in Phase 1B. No endpoint/model availability, cost or
performance is assumed. Local LLM inference, model downloads and runtime installation
are out of scope; previous local-hardware observations remain historical audit facts.

Actual conversations remain blocked from external processing until explicit owner
permission covers provider/endpoint/routing destination/model/permitted data AND agreed
de-identification requirements have been reviewed. A key, enable flag, provider choice
or redaction alone is insufficient. There were no external API calls, credential reads,
external research, model downloads or package installations in this phase.

## Frozen dataset and evaluation boundaries

The original manifest, rubric and grouping implementation were preserved. The partition
is still 80 development calls / 13 groups and 20 held-out calls / 3 groups, 16 groups total.
All 100 source SHA-256 values match. Manifest fingerprint validation and the frozen
policy/grouping-code hashes pass. No resplitting or performance-driven grouping changes.

Only development calls can receive provisional imports. The importer and support-report
entry points hard-code development, and the annotation validator rejects assistance in
test records even if written outside the importer. Held-out labels were not opened or
consulted for development decisions; their session file is absent (checked for existence
only). Full-source integrity checks hash bytes without interpreting held-out labels.
Held-out calls remain reserved for independent human annotation with no suggestions.

## Acceleration workflow and provenance

See ANNOTATION_ACCELERATION.md for owner instructions and exact input fields. Launch:

```powershell
python -m scripts.annotate --partition development --reviewer OWNER
```

The local-only browser UI retains all original evidence/event controls and adds ambiguous/
unreviewed filters, proposal history display, accept/complete, save corrections and reject.
Filters are dynamic within the active session. Every valid edit autosaves atomically;
invalid forms remain unsaved for correction. Completion requires explicit full-call human
attestation, including negatives and event evidence. Navigation waits for accepted saves;
newer edits during a pending autosave are retained for another save rather than silently
cleared. No browser screenshot or real human usability session was claimed.

The importer accepts a local proposal envelope bound to the frozen manifest/source/policy,
with endpoint labels, original evidence IDs, verification/disclosure events, ambiguity and
notes. It requires a genuine owner-supplied permission/de-identification record matching
provider, model, destination and permitted development IDs. It does not obtain permission,
perform redaction or generate suggestions; permissions are auditable self-attestations,
not independently authenticated or cryptographically proven. No approval file was invented.

Imports are all-or-nothing, refuse duplicate/existing annotation overwrite and respect the
same writer lock as the browser. Imported records are ai_provisional drafts, not human-
reviewed. Immutable original proposal content, generator/tool/provider/model/destination,
generation time, permission references and fingerprint remain in optional assistance
metadata. Continuous before/after snapshots retain each correction, actor, time and
acceptance/rejection. Reviewed assisted records stay human_assisted, never human_manual.
A rejection clears active labels to Unlabeled, retains history and stays incomplete.
Later edits invalidate completion. The optional schema extension preserves all existing
manual records. Rubric target definitions and frozen bytes were not changed; the owner's
Phase 1B instruction authorizes this development-only workflow/provenance supplement.

Only if genuine permitted suggestions already exist in a later authorized workflow:

```powershell
python -m scripts.import_provisional --input results/private/proposals.json --permission-record results/private/authorization.json
```

No actual suggestions were generated or imported now: external processing remains
unauthorized, external APIs are prohibited in this phase, and local inference is out of
scope. The owner can begin manual annotation immediately without waiting for suggestions.
Do not copy raw conversations into this chat or a provider playground to accelerate labels.

## Actual annotation coverage and support

The real development store contains:

| Provenance/status | Calls |
|---|---:|
| Missing/unannotated | 80 |
| AI-provisional | 0 |
| Human draft / unreviewed draft / rejected draft | 0 |
| Reviewed manual | 0 |
| Reviewed assisted | 0 |

All 80 development calls are incomplete. There are no real annotation session files for
either partition. No labels, human attestations or class distributions were fabricated.

The report covers Agent profanity, Customer profanity, privacy violations, verification
requests/completions and Agent financial disclosures. Reviewed positive, negative and
ambiguous endpoint support is currently 0 for every endpoint; reviewed event support is
also 0, with 80 calls unreviewed per event. **Class support/prevalence is unavailable**,
not evidence that the dataset has no positives or consists of negatives.

```powershell
python -m scripts.validate_annotations --partition development
python -m scripts.class_support
python -m scripts.validate_annotations --partition development --require-complete
```

The first command validates currently present development records; the completeness gate
remains unsatisfied. The class report reads development sources/annotations only and writes
ignored results/private/development_class_support.json. It separates every provenance,
reports endpoint labels and reviewed positive/negative group support, and event call-level
and Agent-utterance support. Groups may contain both classes. Missing/provisional/draft
records never supply reviewed negatives. Privacy/event-ambiguous reviewed calls are
conservatively excluded from event support; excluded counts are explicit. These counts
are annotation accounting, not prediction accuracy, tuning or held-out evaluation.

## Tests and privacy checks

Final suite: **94 passed, 0 failed, 0 errors, 0 skipped**. All previous 66 tests remain
passing; 28 new synthetic cases cover import permissions, source/policy/schema checks,
no-overwrite/all-or-nothing behavior, held-out rejection, provisional versus human claims,
accept/correct/reject history, dynamic review filtering, class/group/event support,
missing/ambiguous exclusion and provider configuration/secret repr. Tests create synthetic
permissions and reviewer claims only inside pytest temporary directories, never real stores.
Compilation and extracted UI JavaScript syntax checks also pass. No external requests.

Git public-path guard and configured pre-commit hook pass. The privacy sweep checked 308
existing private/probe paths and all were ignored; generated verification files also stay
under the ignored private tree. Public candidates contained no forbidden paths. There are
0 staged files; no commits/remotes or parent-file mutations. The parent tracked-status
fingerprint is unchanged. Real keys, proposal files, history, approvals, source calls and
private support reports remain outside public Git candidates. Fail-closed ignores remain
in place; only the empty .env.example and named public instructions/report were added to
the allowlist. Deliberately bypassing guards is still prohibited by project policy.

## Remaining blockers and gate

AI assistance cannot populate the actual development queue under current permissions.
Human review is needed now, followed by honest class/group support assessment and label
freeze. No test labels may be inferred from groups or development records. Three held-out
groups limit independent evaluation strength. Provider/model choice, genuine permissions,
reviewed de-identification and later transport implementation remain unresolved for LLM
execution. Phase 1B infrastructure is ready, but annotation acceleration results and the
gold dataset are not complete. **Stop before training, threshold tuning and final evaluation.**


## Superseding owner decision, 2026-12-07

The earlier missing-human-review stop is superseded by the accelerated request. See
ANNOTATION_GUIDELINES_V2.md, README.md and PROGRESS.md. 80 structurally validated weak
proposals were generated locally, 0 human reviews invented, and Phases 2?5 proceeded.
Test records are owner AI-assisted, not independently manual. Original bytes are preserved
with a private hash-bound provenance sidecar. No hosted calls were made.
