# Owner instructions: Phase 1B annotation review

The frozen v1 label definitions, 80/20 partition and 16 groups are unchanged. This workflow
supplement is authorized by the owner's Phase 1B instruction: it supersedes only the frozen
rubric's UI/provenance statements about no suggestions being displayed. It does not change
what counts as profanity, verification, disclosure or a violation. Do not edit the frozen
rubric or partition to enable suggestions. Held-out review remains human-only.

## Start now: manual development review

```powershell
python -m scripts.annotate --partition development --reviewer OWNER
```

Read ANNOTATION_GUIDELINES.md. Review the displayed call and all negatives; select the
three endpoint labels, all evidence IDs, meaningful verification requests/responses,
request,response,Agent-completion triples, Agent financial disclosures and ambiguity.
Name-only or unanswered requests are not completed verification. Later verification does
not erase earlier disclosure. Do not infer word order within one utterance. Mark unresolved
cases Ambiguous and use utterance IDs in notes. Do not copy private values into notes/chat.

Validated edits autosave; wait for Saved. Complete review requires the full-call human
attestation. Filters show All, Unreviewed (including provisional/rejected drafts) or
Ambiguous calls; Previous/Next follow the active filter. Go uses the original queue index.
A filter with no matches reports NO_CALLS_MATCH_FILTER. Filter selection is session-local;
restart resumes the saved queue position with All selected. Reapply a filter when needed.
The browser is local-only; no transcripts are printed, uploaded or embedded in public files.

## Suggestions: permission-gated, not currently available

No actual AI annotations have been generated. This phase prohibits external APIs, and
local LLM inference is out of scope. Do not paste or upload calls to a chat, playground or
provider. Groq/OpenRouter selection and credentials do not grant data-processing permission.
The importer does NOT invoke a model or de-identify content. It can only read a local file
that was generated under separately satisfied permissions. Never invent an authorization
record to make an import pass, and do not run a generation job during this phase.

If permitted suggestions already exist in a later authorized workflow, keep them and the
owner's genuine authorization record under results/private. The record must truthfully
contain owner_authorized=true, deidentification_reviewed=true, approved_by, approved_at
(timezone-aware ISO time), reference, provider, model, destination, permitted_call_ids
(development only) and deidentification_reference. These are permission evidence references
and owner attestations, not automatic proof that redaction or authorization is adequate.
For OpenRouter, permission must cover any routing destination; no implicit provider switch.

Close the development browser session before importing, so its writer lock is released:

```powershell
python -m scripts.import_provisional --input results/private/proposals.json --permission-record results/private/authorization.json
python -m scripts.annotate --partition development --reviewer OWNER
```

The input envelope is {manifest_fingerprint, proposals: [...]}. Each proposal must have
EXACTLY: call_id, source_sha256, policy_sha256, labels, evidence, events, notes, generator,
generated_at, permission_reference and deidentification_reference. labels/evidence/events
use the existing annotation schema. generator has tool, provider, model and destination,
all accurate identifiers. generated_at is timezone-aware ISO time. Use only original IDs,
not reindexed redacted-text positions. The owner must verify de-identification preserved
label-relevant meaning and ID alignment. Source hashes still bind the original local call.
Permission references/provider/model/destination must match the authorization record.

Imports are atomic and reject any unknown/test ID, source/policy mismatch, duplicate,
existing annotation overwrite or invalid evidence/chronology. No owner_reviewed/status/
reviewer claims are accepted from the proposal file. A permission record cannot authorize
held-out suggestions through this importer. There is no overwrite or automatic relabeling.

## Accept, correct or reject

A development suggestion is visibly AI-origin and starts as an unreviewed draft. Its
original labels/evidence/events/notes, generator, time, permission references and fingerprint
remain in the private history. Read the entire call, including negative decisions:

- **Accept / complete current suggestion:** check the human attestation and accept only
  after full review. Unchanged content records an acceptance; edited content records a
  correction. Both retain human_assisted provenance, never human_manual.
- **Correct:** edit the usual fields, Save draft / corrections, then attest and Complete
  review when ready. Every accepted edit preserves before/after snapshots and actor/time.
- **Reject:** clears active labels to Unlabeled, retains the original suggestion/history
  and leaves the call incomplete. It is NOT an absent/negative label or completed review.

A later edit invalidates completion. The utility records self-attested human review; it
does not authenticate the reviewer. Do not let AI agents click or attest as a human.
Never transfer one label across a similarity group automatically.

## Coverage and class support

```powershell
python -m scripts.validate_annotations --partition development
python -m scripts.class_support
python -m scripts.validate_annotations --partition development --require-complete
```

The report is written to ignored results/private/development_class_support.json and prints
aggregates only. It reads no test conversations or labels. Counts separate reviewed manual,
reviewed assisted, AI-provisional, human/unreviewed/rejected drafts and missing calls.
Endpoint positives/negatives and positive/negative group support come only from completed
human reviews; provisional/draft labels have separate counts and never become gold.
Groups can contain both positive and negative calls. Missing records are unknown, not
negative. Ambiguous endpoints remain explicit and excluded from binary support.

Verification request/completion and financial disclosure report reviewed call-level and
Agent-utterance positive/negative support. Calls with unresolved privacy/event ambiguity
are conservatively excluded from event support; the report counts those exclusions.
Unreviewed event selections are listed separately and do not imply negative utterances.
These are annotation-support counts, not accuracy or final evaluation. Check positive and
negative support across groups before proposing later training; do not tune thresholds now.

Export partial or complete JSON from the browser; complete export requires every call in
the selected partition reviewed and preserves ambiguity. Do not claim a complete gold set
until review is real. If time is short, report the reviewed subset and provenance honestly.

## Held-out human session

```powershell
python -m scripts.annotate --partition test --reviewer OWNER
```

Use independent human annotation with no suggestions or detector outputs. Do not use test
content/labels for development word lists, prompts, thresholds, model choices or class-based
resplitting. The validator rejects assistance in test records even if written outside the
importer. Source hashes/partition remain frozen. No training, tuning or final evaluation is
authorized by this annotation workflow.


## Owner-authorized accelerated Phase 1B revision (2026-12-07)

This section supersedes earlier full-human-review and independent-manual-test gates.
The historical v1 rubric, partition and test record bytes stay unchanged. Rubric v2 is
in docs/ANNOTATION_GUIDELINES_V2.md. Test labels are owner AI-assisted; legacy manual
origin is corrected by a hash-bound private sidecar, not a fabricated assistance history.
The test rubric evolved during annotation, so evaluation is exploratory grouped holdout.

Local deterministic weak supervision creates development-only proposals. Exact normalized
speaker/dialogue templates within the 13 development groups may propagate only after
independent per-call evidence/chronology validation and matching detection structure.
A normalized template is private and is not a certified anonymized export. Original
utterance indexes/timestamps are never changed. Source/group/partition/policy/template
hashes and representative references are retained privately. Representatives, conflicts
and ambiguous records enter a targeted review queue; there is no invented human review.
Validated provisional labels may train the ML baseline. Ambiguous targets are excluded;
class support and coverage are reported. No held-out data informs development decisions.

Execute accelerate_development, train_models and evaluate as Python modules in order.
New private proposal files do not replace existing human sessions. Existing annotation
UI remains the legacy human-review tool; it does not automatically consume v2 proposals.
No automatic provider use or customer transmission is authorized. Shared hosted sender
requires explicit provider/model/destination and exact reviewed payload authorization.
Missing authorization produces unavailable LLM results, never a rules/ML substitute.
