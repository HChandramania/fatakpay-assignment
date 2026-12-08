# Phase 10 final submission status

The [Phase10 technical PDF](output/pdf/technical_report_phase10.pdf),
[performance report](docs/PHASE_10_PERFORMANCE_REPORT.md),
[requirements verdict](docs/FINAL_ASSIGNMENT_REQUIREMENTS_AUDIT.md) and
[versioned source archive](output/release/submission_phase10.zip) supersede the earlier release summary below.
All previous predictions, labels, partitions and evaluation artifacts remain preserved.

On85 new frozen synthetic evaluation cases, selected Detoxify F1 is0.974 Agent/0.900 Customer.
Local NLI privacy recall is0.900 with11 false positives (F1=0.735). Split OpenRouter privacy
conditional recall/F1=0.800, but end-to-end positive detection is8/20=40%; coverage67/80.
Synthetic authored expectations are not independently human-reviewed gold. Original real
holdout results remain separate and exploratory. No private conversations were sent.

Use **Compare selected Phase10** for Phase8 regex, local Detoxify+NLI and split LLM.
The original comparison remains available as a baseline. For the evaluated LLM configuration,
explicitly configure OpenRouter/openai/gpt-4.1-mini; no automatic provider switch occurs.

Community Cloud: select repository main, entrypoint `cloud_app.py`, and use the documented TOML secrets with `APP_PROVISION_PUBLIC_MODELS="true"`. Hosted memory/model fit remains unverified.

Native setup: install requirements, run `python -m scripts.setup_final_models`, then
`python -m streamlit run app.py`. Public pretrained models are downloaded only during setup;
private inference is local/offline. No private fitted artifacts are required for selected ML.
See [native provisioning and exact environment variables](docs/DEPLOYMENT_READINESS.md).
Docker is optional. Source is published at [HChandramania/fatakpay-assignment](https://github.com/HChandramania/fatakpay-assignment) with private visibility preserved. Streamlit deployment remains incomplete because no Cloud browser session is available.

Reproduce tests with `python -m pytest -q`. Evaluation artifacts are deliberately no-overwrite;
do not rerun frozen evaluation scripts to tune against exposed samples. Reports derive from
saved artifacts. Private full-corpus findings include development calls and are not accuracy
estimates. Raw identifiers and Call ID lists stay out of public reports/packages.

# Final bounded release

The final technical report is [available as PDF](output/pdf/technical_report.pdf) with
[editable source](docs/TECHNICAL_REPORT.md). The [source-only submission archive](output/release/submission_source.zip)
excludes credentials, customer data, annotations, learned models and private findings.
See [release findings](docs/RELEASE_READINESS_REPORT.md) and [exact deployment instructions](docs/DEPLOYMENT_READINESS.md).

One bounded LLM correction and one new independent verification were performed: **4/8
validated**, with remaining provider/validation failures retained. The original **2/12**
results are unchanged. Different samples mean this is not a paired improvement estimate.
All frozen v3 artifacts and the partition are unchanged. No private calls were transmitted.

The app now uses release-r1 with simpler redundant metadata, grounded acceptance text and
one specific-error feedback retry. Wrong evidence/speaker/chronology still fails. No further
open-ended optimization follows. Public three-engine parity requires approved private
provisioning of weak_tfidf_v3.joblib and its hash; the legacy v2 artifact is not needed.
No model distribution or public deployment is claimed. Docker daemon access was denied;
actual public-only Streamlit staging and application acceptance tests passed.

# Collection Review ? FatakPay assignment

A Streamlit application for evidence-grounded collection-call review using regex, trained
TF-IDF ML and genuine Groq inference. The accepted v3 annotations, engines, models and
real-data evaluation remain frozen. This is an exploratory prototype, not legal certification.

## Run

Python 3.13 was used. Install the pinned dependencies in a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:LLM_MODEL='openai/gpt-oss-20b'
$env:LLM_EXTERNAL_ENABLED='true'
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501. This is the verified local service, not a public deployment.
The owner selected `openai/gpt-oss-20b` for synthetic inference. Keep GROQ_API_KEY or
LLM_API_KEY in the ignored local .env, process environment or platform secrets. Do not
paste keys into chat or commit them. Local .env is loaded without interpolation, with
process environment taking precedence. Blank model/disabled external flag produces an
explicit Unavailable result; no model is guessed. See [provider setup](docs/LLM_PROVIDER_SETUP.md).

## Application

- JSON upload, 2 MB / 200-utterance bounds, validation and clear/reset.
- Twelve independent synthetic demonstrations, including uncertain verification.
- All three endpoints and Regex/ML/LLM selection or side-by-side comparison.
- Present, Absent, Ambiguous and Unavailable states; original evidence and timestamps.
- LLM explanations, actual latency/provider identity and returned usage/cost metadata.
- Separate aggregate views for synthetic challenges and the real exploratory holdout.

Consent is off for each new conversation. Arbitrary uploads are kept local even when a
checkbox is checked: private external inference also requires explicit server-approved
processing permission and reviewed exact-payload de-identification. No such permission
exists in this run. No private conversation was uploaded to a provider. Uploads/results
are held in session memory, not saved to disk or shared caches; telemetry is disabled.

## Models and deployment

The accepted local artifact is `models/weak_tfidf_v3.joblib`, intentionally ignored because
models can memorize private data. Before deserialization the app verifies its approved
hash. New public checkouts start safely with ML Unavailable until an independently approved
artifact is provisioned. Set APP_MODEL_PATH and APP_MODEL_SHA256 for that trusted artifact.
No model, dataset, annotation, secret or permission file is included in public source.

[Deployment readiness](docs/DEPLOYMENT_READINESS.md) documents the entrypoint, configuration,
clean staging smoke, limitations and secure model provisioning. No actual public deployment
or deployed URL is claimed. Do not rerun annotation/training/evaluation scripts to improve
observed scores; existing v3 outputs and all earlier experiments are preserved.

## Genuine LLM evaluation

```powershell
.\.venv\Scripts\python -m scripts.run_llm_phase6 --attempt 10 --pace-seconds 30
```

Choose a fresh attempt number; existing outputs cannot be overwritten. The runner sends
only source-defined independent synthetic challenges, performs a genuine configured-model
catalog/strict-schema smoke, then evaluates all methods on those same samples. Provider
failures and invalid evidence remain failures, never regex/ML substitutions. Rate limits
may require pacing. The latest measured results and failures are in
[LLM report](docs/LLM_EVALUATION_REPORT.md) and
[comparative report](docs/COMPARATIVE_EVALUATION_REPORT.md). Synthetic scores cannot replace
or be ranked against the frozen real holdout scores. Local ML recall remains limited.

The new hosted adapter grounds exact model-selected quotes to original character offsets;
missing/nonunique quotes are rejected. It does not infer events or use another classifier
as a fallback. The unchanged v3 validator then checks speaker/evidence/temporal consistency.
Structured JSON alone is not proof of semantic correctness; invalid results are unavailable.

## Verification and project records

```powershell
.\.venv\Scripts\python -m pytest -q
python -m compileall -q app.py src scripts tests
python -m scripts.check_public_files
```

AppTest covers uploads, comparison, consent/reset, errors and missing model behavior.
A clean staging subprocess starts the app with no credentials, private corpus or models;
local HTTP health also passed. No connected browser was available for screenshot QA.
Actual counts and commands are in [PROGRESS.md](PROGRESS.md).

## Phase 8 performance experiments

The independent Phase 8 benchmark contains 60 synthetic cases: 35 development
and 25 frozen evaluation cases. It is not corpus gold and is kept separate from
the exploratory real holdout.

- Improved regex engine: `src/detection_phase8.py`
- Sentence-embedding experiment: `src/ml_phase8.py`
- Detoxify toxicity threshold experiment: `scripts/evaluate_phase8_toxicity.py`
- Synthetic benchmark: `src/phase8_benchmark.py`
- Phase 8 report: `docs/PERFORMANCE_IMPROVEMENT_REPORT.md`
- Frozen aggregate: `results/public/phase8_synthetic_evaluation.json`

The app provides `Regex (Phase 8)` as a separate experimental option. Compare-all
preserves the three mandatory v3 approaches. Embedding and toxicity artifacts
remain private and are not public model distribution.

See [rubric v3](docs/ANNOTATION_GUIDELINES_V3.md),
[corrective report](docs/CORRECTIVE_IMPLEMENTATION_REPORT.md), PRD.md and TRD.md for contracts,
annotation provenance, methodology and frozen real-data results. Hosted private-data
inference, a fresh independent benchmark, public deployment and the final submission PDF
remain separate requirements; this phase stops at application/deployment readiness.
