# Current deployment instructions

Use [STREAMLIT_DEPLOYMENT.md](STREAMLIT_DEPLOYMENT.md) and the tracked placeholder-only
[Secrets TOML example](../.streamlit/secrets.toml.example) for the current Cloud runtime.
They supersede the historical eager-provisioning, local-cache and dependency instructions
below. No classifier/evaluation experiment or threshold change is part of this update.

# Current Phase 10 publication status

Source is pushed to https://github.com/HChandramania/fatakpay-assignment on main; private
visibility is preserved. The owner selected Community Cloud. Use cloud_app.py as entrypoint.
No browser surface is connected, and the in-app browser is unavailable, so an authenticated
Cloud deploy and actual deployed URL could not be verified. GitHub is authenticated in the
network-enabled execution context; the earlier restricted-context failure is resolved.
No private source conversations or fitted artifacts were published. Historical phase notes
below remain for provenance; the final native/Community Cloud instructions govern this release.

# Streamlit deployment readiness

The app is implemented in app.py around the frozen v3 engines. No annotation changes,
ML optimization or retraining occurred. The local service is available at
http://127.0.0.1:8501; its health endpoint returned HTTP 200 / ok. This is not a public URL.

## Local launch

Use Python 3.13 and pinned requirements. Keep the Groq key in the ignored local .env or
process environment. The selected model was explicitly approved for synthetic inference.

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:LLM_MODEL='openai/gpt-oss-20b'
$env:LLM_EXTERNAL_ENABLED='true'
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Local .env is loaded without interpolation. Streamlit platform secrets are supported;
actual process environment wins. Never publish .env or .streamlit/secrets.toml.

## Application coverage

- JSON upload (2 MB / 200 utterances), schema/timestamp validation, clear/reset and
  12 synthetic demonstrations with a synthetic JSON download.
- Regex, ML and genuine hosted LLM selection, side-by-side comparison, all three endpoints
  together or filtered, Present/Absent/Ambiguous/Unavailable outcomes and safe errors.
- Supporting original utterances, speakers and timestamps; verification triples; LLM
  explanations; measured latency, provider/model identity and returned token/cost metadata.
- Separate real exploratory holdout and synthetic aggregate evaluation views, including
  denominators, unavailable samples and incomplete-run warnings. No cross-dataset ranking.
- No intentional upload/result disk persistence, content logging or shared result cache.
  Streamlit holds uploads/results in memory; only approved model resources are cached.
  Clearing removes app results and rotates the upload widget.
- External consent starts off and resets for each new conversation. A checked box cannot
  authorize arbitrary private uploads. Only exact public synthetic fixtures use synthetic
  authorization. Real-data processing needs separate server enablement, reviewed permission
  reference, exact payload hashes, destination/model binding and de-identification review.
- Telemetry disabled, bounded uploads, CORS/XSRF protections on, framework error details
  suppressed. Safe app error codes remain visible. Keys remain server-side.

## Hosting requirements

Entrypoint: app.py. Install requirements.txt and retain .streamlit/config.toml. Configure
provider secrets/model on the platform. No deployment was requested or performed here.
Keep APP_PRIVATE_LLM_ENABLED unset/false for public synthetic demonstrations.

Models remain outside Git because they may memorize private data. The accepted local model
is hash-checked before joblib deserialization. For a separately approved hosted artifact:

```text
APP_MODEL_PATH=/secure/path/weak_tfidf_v3.joblib
APP_MODEL_SHA256=<approved artifact SHA-256>
```

Only provision trusted approved models. A missing/invalid model yields ML Unavailable;
the app does not retrain or use a rule fallback. Public ML parity is therefore conditional
on secure approved model provisioning. No trained artifact was uploaded or distributed.

A future private LLM workflow also needs APP_PRIVATE_LLM_ENABLED=true and a reviewed
LLM_PERMISSION_FILE under results/private with the actual approved payload hashes and
deidentification_reference, plus per-run consent. No such authorization exists in this run.
Hosting access controls and provider retention/routing require review before real sensitive
usage. Provider account rate/budget limits are still necessary; this is not a production SLA.

## Observed smoke tests

AppTest exercises startup, comparison, input/consent reset, valid/invalid upload, clearing
and missing-model behavior. Service tests check private-upload denial, exact-fixture
authorization, evidence/timestamp alignment and no fallback. These tests use synthetic
data and mocks for external calls; genuine provider runs are reported separately.

scripts.check_deployment copied only app/source/requirements/config/public aggregates to
an ignored clean directory and ran AppTest there in a subprocess, without credentials,
corpus, annotations or models. Startup, synthetic regex and explicit missing-model/LLM
states passed. Local HTTP health passed. No connected browser was available, so no
screenshot-based visual verification is claimed. Full regression counts are in PROGRESS.md.

Ready for local synthetic demonstrations; public hosting remains conditional on platform
setup, secrets, rate controls and approved model provisioning. Actual deployment and
technical PDF generation are outside this stopping point.

Final regression: **173 passed, 0 failed/skipped in 9.51s**. Compileall and pip check passed. Public path guard:89 candidates,0 blocked. All39 accepted files and26 original v3 frozen files remained unchanged;458/458 checked private paths ignored. Final local health is HTTP200/ok. No public deployment performed.


## Final safe deployment recipe

A new Dockerfile and fail-closed .dockerignore copy only explicit app/public files, run as
UID 10001 and never include .env, private results or models. Docker daemon/config access
was denied locally, so the Docker build is unverified; clean public-only AppTest staging
was actually executed. No public deployment was initiated.

1. Obtain owner approval for models/weak_tfidf_v3.joblib; do not publish it. V2 is legacy
   and is not needed by the app. Provision only the approved v3 file to a private host path.
2. Record its SHA-256 locally. Grant only the container identity read access. Do not make
   the learned artifact public or world-readable. Mount it read-only; do not bake it in.
3. Create a private host environment file with these variables (never commit its contents):

```text
LLM_PROVIDER=groq
LLM_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=<host-managed secret>
LLM_EXTERNAL_ENABLED=true
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=1
APP_PRIVATE_LLM_ENABLED=false
APP_MODEL_PATH=/run/models/weak_tfidf_v3.joblib
APP_MODEL_SHA256=<approved model SHA-256>
LLM_INPUT_USD_PER_MILLION=0.17
LLM_OUTPUT_USD_PER_MILLION=0.36
```

The rates are optional list-price estimates checked on 2026-12-07; verify them for later
runs. No private-data permission file should be supplied to a public synthetic demo.

## Phase 8 measured additions

The public app exposes `Regex (Phase 8)` as a separate experimental option.
Compare-all remains limited to the three mandatory v3 approaches. Sentence-embedding
and Detoxify candidates are not public artifacts and are not silently substituted in
the app. The Phase 8 public aggregate is synthetic-only and reports LLM coverage,
failures and aborts explicitly. No private model or benchmark data was added to the
release archive.

```bash
docker build -t collection-review:release .
docker run --rm --read-only --tmpfs /tmp --env-file /secure/collection-review.env   --mount type=bind,src=/secure/approved/weak_tfidf_v3.joblib,dst=/run/models/weak_tfidf_v3.joblib,readonly   -p 127.0.0.1:8501:8501 collection-review:release
```

4. Check http://127.0.0.1:8501/_stcore/health, open the app and verify all three runtime
   states. Use synthetic examples only, explicit external consent and provider budget/rate
   controls. Keep public exposure behind the hosting access controls approved by the owner.
   An absent/hash-mismatched model is a visible readiness failure, not a successful ML deployment.
5. Before distributing any source package, run scripts.audit_release_package with the report
   dependencies installed. The source-only submission archive intentionally excludes both
   models. Provide the approved artifact privately only after review; approval is not inferred.

The current default app uses release-r1, which retains the original v3 semantic validator.
The original2/12 evaluation remains visible separately; the new8-case verification is also
separate. Both coverage limits and all provider failures remain explicit. No required
method was silently replaced or declared operational on a host lacking its artifact.


## Phase 10 native Python deployment (Docker is optional)

The selected experimental ML path uses publicly pretrained Detoxify original and NLI
DeBERTa-small, not private fitted joblibs. Retain Apache-2.0 notices/model cards. Provision
only trusted official checkpoints; never load arbitrary uploaded torch/joblib weights.
The legacy TF-IDF and Phase8 fitted embedding artifacts still require owner approval for
transfer and are excluded. Selected Phase10 inference does not require those fitted files.

On an approved host with sufficient CPU/RAM, extract the public source package and run:

```bash
python -m venv .venv
# Activate the virtual environment using your platform's standard command.
python -m pip install -r requirements.txt
python -m scripts.setup_final_models
python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Setup downloads public pretrained weights only; it never reads conversations. Inference
uses cached weights and local CPU. Model weights exceed1GB combined; allow at least4GiB
RAM as a planning assumption, not a verified minimum. The NLI-only measured process private
commit was2.13GiB; combined host resource suitability must be smoke-tested. Prefer CPU torch
wheels supported by the hosting platform. Do not use a free low-memory host without testing.

Configure server environment or flat Streamlit secrets (never repository literals):

```text
LLM_PROVIDER=openrouter
LLM_MODEL=openai/gpt-4.1-mini
LLM_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_API_KEY=<platform secret>
LLM_EXTERNAL_ENABLED=true
LLM_MAX_RETRIES=0
LLM_TIMEOUT_SECONDS=60
LLM_INPUT_USD_PER_MILLION=0.40
LLM_OUTPUT_USD_PER_MILLION=1.60
APP_PRIVATE_LLM_ENABLED=false
APP_NLI_CACHE=results/private/phase10_hf_cache
```

Optional cache overrides: APP_DETOXIFY_CHECKPOINT is the trusted official438MB checkpoint;
The bert-base-uncased tokenizer/config must be provisioned in the service account cache. The defaults
match setup_final_models and the service account's cache. Provision caches during build/startup
setup, before offline inference. Configure a persistent private cache for ephemeral hosting.
No original-dataset permission file is supplied to a public demo. Keep per-run consent.
The selected split transport has one validation-feedback retry in addition to configured
network retries; MAX_RETRIES=0 reproduces the evaluated no-network-retry setting.

Select **Compare selected Phase10** (or the individual Phase10 options) in the app. The
original Compare all approaches intentionally remains the frozen baseline comparison.
The configured provider/model is displayed; it is never silently changed to OpenRouter.
Groq remains supported by the common transport, but its Phase10 development result was worse.

Before exposure: verify health, run synthetic consent/no-consent analyses, inspect all three
results and evidence, confirm missing-cache/provider failures are explicit and verify no
private upload reaches a provider. Native Python staging is supported; Docker is not a
prerequisite. No authenticated hosting account/repository destination or verified public
Streamlit URL was supplied. Public deployment remains incomplete for that reason, rather
than because Docker is required. Never substitute the local URL for a public deployed URL.


## Selected target: Streamlit Community Cloud

The owner selected Community Cloud on2026-12-08. GitHub publication is complete to HChandramania/fatakpay-assignment; Cloud browser access remains unavailable.
Authenticate locally with `gh auth login`; never send credentials through chat. Publish only
the audited source archive to the specified owner-approved repository, not the entire workspace.

1. Connect the GitHub account to Community Cloud and select the audited repository/branch.
   Select **cloud_app.py** as the entrypoint. It uses the existing interface; no Docker required.
2. Set Python to a supported version matching the pinned dependencies (tested locally3.13).
3. In Advanced settings / Secrets, add the flat provider variables from the native recipe,
   plus `APP_PROVISION_PUBLIC_MODELS="true"` and `OMP_NUM_THREADS="2"`, `MKL_NUM_THREADS="2"`.
   The entrypoint explicitly downloads only public pretrained resources before reading any
   conversation. No private joblib, corpus or permission file is provisioned. Startup failures
   remain explicit and do not silently replace ML with rules or LLM.
4. Wait for provisioning, verify the actual URL/health and exercise Compare selected Phase10
   on synthetic examples. Do not call it successfully deployed until this is observed.
5. Confirm available RAM against measured requirements. Community Cloud resource limits can
   stop this model combination; no claim of fit is made without an actual hosted smoke test.
   If provisioning/inference exceeds host resources, full three-method deployment remains
   incomplete; do not silently disable ML and claim parity.

Official instructions: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
and https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account .
Resource troubleshooting: https://docs.streamlit.io/knowledge-base/deploy/resource-limits .


Community Cloud Secrets uses TOML, not the shell environment-file syntax above. Example:

```toml
LLM_PROVIDER = "openrouter"
LLM_MODEL = "openai/gpt-4.1-mini"
LLM_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = "<paste the key directly into platform secrets, never Git>"
LLM_EXTERNAL_ENABLED = "true"
LLM_MAX_RETRIES = "0"
LLM_TIMEOUT_SECONDS = "60"
LLM_INPUT_USD_PER_MILLION = "0.40"
LLM_OUTPUT_USD_PER_MILLION = "1.60"
APP_PRIVATE_LLM_ENABLED = "false"
APP_PROVISION_PUBLIC_MODELS = "true"
APP_NLI_CACHE = "results/private/phase10_hf_cache"
OMP_NUM_THREADS = "2"
MKL_NUM_THREADS = "2"
```

Choose repository HChandramania/fatakpay-assignment, branch main, entrypoint cloud_app.py.
Do not put a reviewed private-payload permission file on this public demonstration host.
No deployed URL is supplied until actual Cloud deployment and synthetic inference are verified.
