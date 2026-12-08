# Phase 0 dataset audit

Date: 2026-12-07 (Asia/Calcutta). Verdict: **CONDITIONAL GO** for owner-reviewed annotation.
No labels, detector outputs, training, external LLM calls or deployment were produced.
AGENTS.md, PRD.md, TRD.md and the original assignment were read completely before changes.

## Scope and provenance

All 100 local JSON files were read in place, including every one of their 790 utterances.
This was a programmatic content and structural audit, not human semantic adjudication.
No ZIP was present or needed; no source was extracted, moved or rewritten. There are no
non-JSON files in the dataset directory. Call identifiers, relative source paths, SHA-256
hashes, validation results and provisional group membership are retained only in ignored
`results/private/inventory.json`. An ignored aggregate JSON accompanies it. No gold labels
or schema label fields were present. No raw text or customer values were printed.

## Structure, chronology and completeness

- 100/100 calls schema-valid; 0 malformed JSON, duplicate object keys, duplicate filename IDs,
  missing/extra fields, unsupported speakers, empty calls or empty/non-string text.
- Speakers: 455 Agent utterances and 335 Customer utterances. Every call contains both roles.
- All timestamps are finite, numeric and nonnegative, with end after start. No backwards
  start ordering, overlapping intervals, tied starts or zero-duration utterances were found.
- Original array indexes, speakers and timestamps remain untouched. Chronology checks use
  source order; later processing must retain original indexes even if it sorts other inputs.
- Structural completeness does not establish recording completeness, correct diarization,
  accurate transcription, real identity verification or faithful word-level timing. No audio
  or reference metadata was available to verify these properties.

| Measure | Minimum | Median | p95 (nearest rank) | Maximum |
|---|---:|---:|---:|---:|
| Utterances per call | 6 | 8 | 9 | 10 |
| Characters per utterance | 4 | 47.5 | 78 | 98 |
| Whitespace tokens per utterance | 1 | 9 | 14 | 16 |
| Call span in seconds (last end minus first start) | 22.9 | 35.15 | 42.3 | 44.1 |
| File bytes | 774 | 1055.5 | 1222 | 1320 |

## Language and potentially sensitive content

All 100 calls contain Latin letters; none contains Devanagari or other-script letters.
A supplementary check found all text ASCII. The small romanized-Hindi cue list matched
0 calls. English identity/financial vocabulary appears throughout; this suggests an
English-oriented initial rubric, but does not prove language identity or absence of
code switching. No language model or external language service was used.

Screening counts are calls containing a cue, not verified PII or target-class labels:
financial-context terms 100; identity-context terms 77; name-context terms 69;
email-shaped strings 0; long digit-sequence candidates 0. Supplementary local screening
found birth-related context in 37 calls, address context in 12, account context in 77,
name/confirmation context in 74, question marks in 100, and selected redaction markers in 0.
Names, short identifiers, dates, addresses and financial details can evade these patterns.
Absence of a phone/email pattern does not establish anonymization. Treat the entire
corpus and all derived records as private. No customer values appear in this report.
Supplementary screening was a one-off local aggregate check; the core audit command
reproduces the primary cue counts, not these supplementary counts.

## Duplicates and leakage

There are 0 byte-identical groups and 0 exact normalized speaker/text groups.
For near duplicates, normalize NFKC, casefold and whitespace in joined text; screen length
ratio >=0.90, then character SequenceMatcher similarity >=0.90 with autojunk disabled.
All 4,950 pairs were considered (length filtering precedes similarity). There are 396
qualifying pairs. Connected components, also joining exact normalized matches, produce
16 provisional groups: sizes 17, 12, 11, 9, 8, seven groups of 5, 3, 2, 2 and 1.
Fifteen groups contain multiple calls. These are similarity/template candidates, not proof
of duplicate recordings; role sequence is included in exact matching but not near matching.
Small wording edits may change target labels, so never propagate labels across a group.
Transitive grouping is deliberately conservative for leakage prevention. Lower-similarity
repeated templates may remain; review grouping before freezing the split. Do not tune this
threshold against test performance. A random call or utterance split is inappropriate.

## Local environment and feasibility

Observed Python 3.13.15, pytest 9.1.1 and pydantic 2.13.5. scikit-learn, pandas,
joblib, Streamlit, torch, transformers and llama-cpp-python are absent. Phase 0 uses the
standard library and existing pytest; no packages were installed. requirements.txt pins
only the tested test dependency. The TRD's proposed Python 3.11 is a proposal rather than
an assignment constraint; using existing 3.13 for this audit avoids environment setup delay.
ML/app dependencies must be selected and tested when their phases are authorized.

Hardware fallback inspection found 16 logical CPUs, 15.37 GiB physical RAM and 2.17 GiB
available at the observation time. Processor identifier: AMD64 Family 23 Model 104.
Registry reports AMD Radeon integrated graphics and 512 MiB dedicated adapter memory;
this is not total shared GPU memory or evidence of supported inference acceleration.
CIM queries were denied. nvidia-smi and llama.cpp CLI/server were not on PATH.
Ollama client 0.31.1 is installed, but its local loopback server was unreachable and its
standard manifests directory contains no installed models. No inference was attempted.
The loopback availability request carried no corpus data and used no proxy.

CPU TF-IDF is the practical later ML baseline. For the LLM, benchmark a small quantized
instruction model only after owner approves download/runtime choice, checks its license,
and frees memory; no model is selected or downloaded in Phase 0. Current free memory is
not enough to promise useful local inference. Do not assume hosted Streamlit can run it.
A missing LLM must be reported unavailable, never replaced with rules. A public live LLM
remains a later assignment-completeness risk.

## Proposed annotation and evaluation gate

1. Owner confirms rubric, reviewer availability and identity-completion policy. Use the
   assignment examples; name-only greetings and questions alone should not establish
   successful verification. Resolve account confirmation, customer-supplied details,
   generic payment requests, same-turn ordering and later verification explicitly.
2. Review similarity groups locally and reserve roughly 3-4 entire groups (~20 calls,
   subject to group sizes) for test before tuning. Target 80/20 by calls, but prioritize
   group isolation over exact ratio. Freeze seed, hashes and membership. No split was
   created in this phase. With only 16 groups, test uncertainty will be substantial.
3. Aim to owner-review all 100 short calls (790 utterances), budget approximately 45-60
   minutes plus adjudication; this is an estimate, not a measured review rate. Blindly
   label the held-out calls without showing detector suggestions. Keep test content out
   of lexicons, prompt examples and model feature fitting. Use development-only rubric
   pilot; freeze policy before final test annotation. If stratifying with reviewed labels,
   do it once before any tuning and document the rule rather than hunting favorable splits.
4. Record independent agent profanity, customer profanity and privacy violation endpoints,
   original-index evidence, verification request/response/completion, and agent disclosure
   events. Allow unknown, reviewer provenance and adjudication. Review negatives too.
   No predictions or cue matches are gold truth. No class prevalence is known yet.
5. Fit text transforms and classifiers only on development groups; use group-aware CV
   only where class/group support permits (start with 3 folds, reduce or omit if needed).
   Freeze thresholds/prompts before evaluating the shared untouched reviewed test set.
   Report TP/TN/FP/FN, support, accuracy/precision/recall/F1, eligible denominators,
   abstention/error coverage and undefined metrics. Report common-success comparisons
   alongside full-test coverage; emphasize counts over precise-looking percentages.
6. If review time or class support is insufficient, label a clearly reviewed subset and
   report unreviewed/weak labels separately. Mark one-class trained engines unavailable
   where necessary; do not fabricate training data or metrics. Full-corpus findings later
   belong in ignored private outputs, separately from held-out performance.

## Task-specific challenges and decisions

High template similarity can inflate apparent ML generalization. Short calls make local
LLM context manageable but give few distinct examples. Profanity requires speaker-level
labels, contextual abuse decisions and benign-versus-insult distinctions; prevalence is
unknown until Phase 1. Financial vocabulary is present in every call and cannot itself
identify violations. Identity-related questions may precede, follow or fail to establish
completion; only event evidence and chronology can support the assignment check. No
legal compliance certification can be inferred from these transcripts.

Approval needed for Phase 1 rubric/split and reviewer plan; later for runtime/model
download and dependency setup. External transmission has no authorization and is disabled
by policy. Do not resolve local LLM limitations by silently using hosted inference.

## Repository and verification

Minimal scaffold: src/audit.py, scripts/inspect_dataset.py, synthetic fixture, tests,
requirements.txt, pytest.ini, README.md, .gitignore, this report and PROGRESS.md.
No detector or empty future engine modules were added. Originals and private artifacts
are ignored. Git root unexpectedly resolves to the parent Desktop with unrelated modified,
deleted and untracked work. No files in this project were tracked at initial inspection.
No Git initialization, staging, commits, pushes or deployment occurred. A separate public
repository/export needs an explicit later decision; never stage the parent repository.

Initial tests: 15 passed, 1 setup error (default OS temporary-directory access denied).
Explicit workspace temporary-directory rerun: 16 passed. Final standard command results
are recorded in PROGRESS.md. Tests cover structural failures, chronology, original-data
preservation, malformed JSON, duplicate grouping and output text exclusion using synthetic
input only. Later engine, leakage and evidence tests are deferred to their phases.

Verdict: **CONDITIONAL GO**. Dataset structure supports Phase 1; evaluation requires
grouped splitting and owner-reviewed labels. LLM feasibility, limited independent groups,
unknown class support and parent Git boundaries remain material risks. Stop at Phase 0.
