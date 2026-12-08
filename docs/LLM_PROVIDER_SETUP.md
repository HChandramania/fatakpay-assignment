# Groq / OpenRouter configuration

Groq is primary. The owner selected openai/gpt-oss-20b for synthetic inference. Its actual
model catalog and strict structured-output readiness test succeeded. No private-data
processing authorization follows from that selection or from possessing a key.

## Local or hosted setup

Set GROQ_API_KEY (or LLM_API_KEY) in the ignored local .env, process environment or Streamlit
platform secrets. Do not paste a key into chat, reports or source. The current code loads
only the explicit local .env without interpolation; process variables override file values.
Streamlit named secrets are supported as well. .env.example contains placeholders only.

```powershell
$env:LLM_MODEL='openai/gpt-oss-20b'
$env:LLM_EXTERNAL_ENABLED='true'
.\.venv\Scripts\python -m streamlit run app.py
```

Or use GROQ_MODEL rather than LLM_MODEL. The user's local .env currently has a key but a
blank model and a false external flag; process-only overrides were used for measured runs,
without editing that secret file. An unset model stays Unavailable; no model is guessed.

To run another explicitly requested independent synthetic experiment, choose a fresh
attempt number; existing outputs refuse overwrite:

```powershell
.\.venv\Scripts\python -m scripts.run_llm_phase6 --attempt 10 --pace-seconds 30
```

No further benchmark run is needed for the current stopping point. Attempts01?09 are
preserved. The latest attempts have low evidence-validation coverage; genuine outputs
and failures are reported in LLM_EVALUATION_REPORT.md, not replaced by cached demonstrations.

## Provider mechanism and bounds

The smoke first lists /models, then requests a minimal strict JSON-schema readiness
response from the exact configured model. Current genuine smoke succeeded. Strict output
is model-specific; consult [Groq structured outputs](https://console.groq.com/docs/structured-outputs).
OpenRouter is an optional explicitly configured alternative using LLM_PROVIDER=openrouter,
OPENROUTER_API_KEY and OPENROUTER_MODEL; it additionally checks advertised structured_outputs
capability. No automatic model/provider switch occurs.

Only the standard HTTPS Groq/OpenRouter base URLs are accepted; redirects are rejected.
The explicit client User-Agent resolved the observed default-urllib HTTP403. Timeout is
1?60 seconds and LLM_MAX_RETRIES is0?2; completion/validation attempts are bounded by
retries+1. Retry-After is capped at60 seconds. Invalid generations, evidence failures,
rate limits and authentication errors stay explicit. No rule/ML inference substitutes for LLM.

Provider schema uses exact quotes; local unique exact matching grounds character offsets,
then the unchanged v3 contract validates speaker/evidence/chronology and concise explanations.
This does not guarantee semantic correctness. Evidence-invalid outputs remain Unavailable
in the UI. The final evaluation used zero retries, one genuine call per challenge and30s
pacing; other attempts and their failures remain available.

Token usage is provider-returned, including received rejected outputs. Optional
LLM_INPUT_USD_PER_MILLION / LLM_OUTPUT_USD_PER_MILLION provide documented list rates.
For the measured final run,0.17/0.36 USD per million were checked against
[Groq's model table](https://console.groq.com/docs/models) on2026-12-07. Estimates are not
invoices or total project costs. Missing usage/rates remain unknown, not zero.

## Privacy and app consent

The runner accepts no private call path: it constructs only the12 independent synthetic
fixtures. The app can send those exact fixtures only after per-run consent and enabled
provider configuration. A checkbox alone cannot authorize arbitrary uploads. Private calls
also need APP_PRIVATE_LLM_ENABLED, a reviewed ignored LLM_PERMISSION_FILE under results/private,
exact approved payload hashes, destination/model binding and de-identification reference.
No such authorization was supplied or used; private calls sent remains zero.

The app stores no uploads/results on disk or shared caches. Public deployments should
use synthetic data. See DEPLOYMENT_READINESS.md for approved ML artifact provisioning and
public-host limitations. Never commit .env, Streamlit secrets, private permissions or models.
