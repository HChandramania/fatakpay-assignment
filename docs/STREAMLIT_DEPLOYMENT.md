# Streamlit Community Cloud deployment

## Deployment configuration

| Setting | Value |
|---|---|
| Repository | `HChandramania/fatakpay-assignment` |
| Branch | `main` |
| Entrypoint | `cloud_app.py` |
| Python | **3.13** (select explicitly in Advanced settings) |
| Dependency file | Root `requirements.txt` |
| Secrets | Contents of `.streamlit/secrets.toml.example`, with the placeholder key replaced |

The repository is private. Connect its owner account to Community Cloud and grant repository access. No Docker image is needed to deploy there; the container used for verification is only a clean Linux test environment.

## Exact Secrets TOML

```toml
LLM_PROVIDER = "openrouter"
LLM_MODEL = "openai/gpt-4.1-mini"
LLM_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = "REPLACE_WITH_YOUR_OPENROUTER_KEY"
LLM_EXTERNAL_ENABLED = true
LLM_TIMEOUT_SECONDS = 60
LLM_MAX_RETRIES = 0
APP_PROVISION_PUBLIC_MODELS = true
APP_PRIVATE_LLM_ENABLED = false

# Optional cost estimates:
LLM_INPUT_USD_PER_MILLION = 0.40
LLM_OUTPUT_USD_PER_MILLION = 1.60
```

These are native TOML booleans/numbers; the app normalizes them before provider configuration. Do not add tables around these settings. Never upload `.env` or a real `secrets.toml` to GitHub.

Groq remains supported: replace provider with `groq`, model with `openai/gpt-oss-20b`, base URL with `https://api.groq.com/openai/v1`, and use `GROQ_API_KEY` instead of the OpenRouter key. No provider switch happens automatically. The OpenRouter example reproduces the selected task-separated hosted configuration; selecting a provider never grants private-data processing permission.

## Runtime resources

The Cloud profile maps the ordinary Regex, Machine learning and LLM choices to the current temporal rules, Detoxify + selected NLI, and split hosted extractor. Native baseline options remain available in `app.py`; the Cloud profile does not require their private fitted weights.

No classifier or tokenizer is loaded during page startup. On ML demand:

- Profanity loads only the original Detoxify checkpoint and its pinned BERT tokenizer/config.
- Privacy loads only `cross-encoder/nli-deberta-v3-small` at revision `fa2804872c3b4bd748f38c0185cc85775361e735`.
- All-endpoint analysis loads both. Each resource is process-cached with `st.cache_resource`, one cached configuration per model.
- First use can download fixed public resources only when `APP_PROVISION_PUBLIC_MODELS=true`. Subsequent model inference reads local files only.

Downloads use a writable service-account cache, defaulting to `~/.cache/fatakpay-assignment`. No local Windows home path, private inventory, trained joblib, evaluation row or owner cache is required. Optional server overrides are `APP_MODEL_CACHE`, `APP_NLI_CACHE`, `APP_DETOXIFY_CHECKPOINT` and `APP_DETOXIFY_HF_PATH`; omit them for Community Cloud. The Detoxify checkpoint is checksum-checked and loaded with `weights_only=True`; NLI uses safetensors and a pinned public revision.

For native setup, `python -m scripts.setup_final_models` prefetches files without constructing classifier objects. The app otherwise provisions on demand. Rejected MiniLM/sentence-transformer models are not loaded or installed by production requirements. They remain an optional development dependency for historical tooling.

## Linux and CPU dependencies

Production requirements explicitly select `torch==2.15.0+cpu` on Linux from the official PyTorch CPU index, preventing implicit CUDA/NVIDIA dependency installation. Non-Linux environments use the matching PyTorch release without the Linux wheel suffix. Python 3.13 Linux x86-64 wheels were checked before pinning. Do not use the development/report requirements as the Cloud app dependency file.

Developers run tests with `pip install -r requirements-dev.txt`. Detection thresholds, model revisions, prompts and stored evaluation artifacts are unchanged by the deployment refactor.

## Privacy and failure behavior

Community Cloud is a synthetic-only external-inference demonstration. The Cloud profile forces private hosted processing off, even if a secret attempts to enable it. Only exact built-in synthetic payloads can be authorized; arbitrary uploaded conversations remain local regardless of consent. No private permission file is provisioned.

Consent resets on input changes. Missing resources, download errors, invalid provider responses and resource-limit failures must remain explicit; no engine falls back to another. Setup and model caches contain public resources only, not uploaded conversations. Telemetry remains disabled.

## Resource limits

The two model weight files total approximately **1.0 GB decimal** before PyTorch, tokenizer, Streamlit and activation memory. Lazy loading avoids this cost for Regex/LLM-only use, and task-specific inference avoids the other classifier. All-endpoint ML still requires both models and must fit the actual host quota. Upload bounds do not guarantee that a long permitted conversation fits memory or completes quickly.

Streamlit's published limits are variable and may change; its documentation lists approximately 690 MB–2.7 GB memory and up to two CPU cores. Do not interpret the upper bound as guaranteed capacity. A successful local Linux smoke test is not a hosted load test or deployed-URL verification. Concurrent sessions and large inputs can exceed limits; do not silently remove ML to claim a complete deployment.

## Verification record

Verified on 2026-12-08 using a new Debian Bookworm/Python 3.13.18 image, installed from production requirements, with audited source only. No private data, joblib artifacts, local tokenizers, model caches or real Secrets file was copied into the image. A single exact built-in synthetic conversation was used; this is deployment verification, not a new classifier benchmark.

| Check | Observed result |
|---|---|
| Python / PyTorch | 3.13.18 / 2.15.0+cpu; CUDA runtime `None` |
| Production dependency integrity | `pip check` passed; no NVIDIA or sentence-transformer packages |
| Windows regression / targeted tests | 222 passed in 28.33s; final Cloud/Secrets checks 8 passed in 11.46s |
| Source-only UI startup | Passed; 1.88 seconds, no Torch import or model files written |
| Fresh public provisioning + ML | Passed; about 190 seconds including downloads, model loading and first inference |
| Cached-file startup + ML | Passed; first ML inference about 9.17 seconds including model construction |
| Same-process cached ML | Passed; about 1.05 seconds; resource-object identity checks passed |
| Peak RSS | 1,304 MiB fresh run; 1,271 MiB cached run |
| Memory-limit check | Fresh run used a 4 GiB container; cached inference also passed at 2 GiB |
| Actual Streamlit server | `cloud_app.py` health endpoint returned HTTP 200 / `ok` |
| Regex / ML / split LLM | All returned Absent for both profanity endpoints and Present for privacy on the synthetic fixture |
| Genuine hosted inference | OpenRouter GPT-4.1 Mini; both task requests validated first attempt, about 3.30 seconds total |
| Observed LLM usage / estimated cost | 716 input + 61 output = 777 tokens; USD 0.000384 at the configured estimate rates |
| Privacy controls | No-consent and modified-upload external requests blocked; private external calls: zero |
| Loader parity | Revised local Detoxify loader matched original loader scores exactly on the synthetic parity check (maximum absolute difference 0.0) |

The live-smoke PowerShell wrapper marked stderr warnings as native errors despite a complete successful result record. A subsequent captured subprocess smoke returned exit code 0. Warnings were from bare-mode Streamlit and Torch JIT deprecation, not substituted predictions. Initial smoke harness relative-path failure was corrected before inference verification.

Results are operational observations from one synthetic input. They are not throughput guarantees or evidence of hosted Community Cloud capacity. The lower quota in Streamlit's published range is below measured ML needs. Fresh provisioning under a 2 GiB cap, long-input behavior, concurrent-session capacity and an actual Community Cloud URL have not been verified. If the assigned Cloud quota is inadequate, full ML availability remains a hosting blocker; do not replace it silently or claim successful deployment.

## Official references

- [Entrypoint and Python selection](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [Linux dependency installation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [Streamlit Secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
- [Resource limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#resource-limits)
- [Official PyTorch CPU wheels](https://download.pytorch.org/whl/cpu/torch/)
