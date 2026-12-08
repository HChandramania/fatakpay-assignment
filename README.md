# Loan Collection Conversation Analysis

A Streamlit application for evidence-grounded review of debt-collection conversations, built for the FatakPay AI Engineer assignment. It compares Regex, machine-learning and hosted LLM approaches to detect:

- **Agent profanity:** profane or abusive language spoken by the agent.
- **Customer profanity:** profane or abusive language spoken by the customer.
- **Privacy violations:** agent disclosure of customer-specific financial information before qualifying identity verification.

The application supports human review. It is an exploratory prototype, not legal certification or an automated enforcement system.

## Features

- JSON conversation upload and built-in synthetic demonstrations.
- Individual task selection and side-by-side approach comparison.
- **Present**, **Absent**, **Ambiguous** and **Unavailable** result states.
- Supporting utterances, speaker attribution and original timestamps.
- Inference latency, provider identity and available LLM usage metadata.
- Aggregate evaluation views with coverage and failure counts.
- Explicit consent and server-side authorization for external processing.

## Detection approaches

| Approach | Profanity detection | Privacy detection |
|---|---|---|
| Regex | Patterns for explicit abuse, insults, threats and masked profanity | Verification/disclosure patterns with chronological state tracking |
| Selected ML | Local Detoxify classifier with a development-calibrated toxicity threshold | Local pretrained DeBERTa NLI event classifier followed by deterministic aggregation |
| LLM | Structured, speaker-specific abuse extraction | Structured verification/disclosure extraction with locally derived chronology |

The selected ML configuration uses `unitary/toxic-bert` through Detoxify and `cross-encoder/nli-deberta-v3-small`. A privately trained word/character TF-IDF baseline is also retained. Groq and OpenRouter share one configurable OpenAI-compatible transport; providers never switch automatically.

LLM outputs must pass schema, evidence-reference, speaker and temporal validation. Failed inference is reported explicitly and is never replaced with another approach's prediction.

## Privacy rubric

Name-only confirmation does not qualify as identity verification. A substantive identity request requires a relevant customer response and observable explicit or contextual acceptance. “Thank you” alone does not establish verification.

Outstanding balances, overdue EMI amounts, failed payment status and material account details qualify as financial disclosures. Generic references to loans or credit cards do not. Textual ordering can establish acceptance before disclosure within the same utterance; subsequent verification never erases an earlier violation. Unresolved verification remains ambiguous.

See the [annotation rubric](docs/ANNOTATION_GUIDELINES_V3.md) for complete definitions.

## Quick start

Python **3.13** was used for verification. From the repository root, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m scripts.setup_final_models
python -m streamlit run app.py
```

Open **http://localhost:8501**.

The setup command downloads public pretrained model files and tokenizers without reading conversations or constructing classifiers. Subsequent ML inference runs locally using cached resources. Production Linux requirements explicitly use CPU-only PyTorch; development dependencies are separate. Combined model weights exceed 1 GB; check available memory before deployment.

### Using the application

1. Choose a synthetic demonstration or upload JSON.
2. Select the detection task and approach. Use the selected-model comparison option for pretrained ML and task-separated LLM inference.
3. If using an LLM, review the configured provider and enable consent for that analysis.
4. Click **Analyze conversation** and inspect the results and evidence.

The original comparison uses baseline engines. Its TF-IDF option needs an approved private artifact; without it, that option correctly reports **Unavailable**. The selected pretrained ML option does not require private fitted weights.

## Conversation format

Each JSON file contains an ordered array of utterances:

```json
[
  {
    "speaker": "Agent",
    "text": "Please confirm your date of birth.",
    "stime": 0.0,
    "etime": 3.0
  },
  {
    "speaker": "Customer",
    "text": "12 March 1990.",
    "stime": 3.1,
    "etime": 5.0
  },
  {
    "speaker": "Agent",
    "text": "Thank you. Your outstanding balance is 500.",
    "stime": 5.1,
    "etime": 8.0
  }
]
```

This example is synthetic. Speakers must be `Agent` or `Customer`; text must be nonempty and timestamps must be valid and ordered. Uploads are limited to **2 MB**, **200 utterances** and **100,000 text characters**. Original zero-based utterance indexes and timestamps are preserved.

## LLM configuration

Store credentials in environment variables, the ignored local `.env`, or platform secrets. Create a configuration file without overwriting an existing one:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Configure one provider and model explicitly:

| Setting | Groq | OpenRouter alternative |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `openrouter` |
| `LLM_MODEL` | `openai/gpt-oss-20b` | `openai/gpt-4.1-mini` |
| Provider key variable | `GROQ_API_KEY` | `OPENROUTER_API_KEY` |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | `https://openrouter.ai/api/v1` |

Shared settings:

```dotenv
LLM_EXTERNAL_ENABLED=true
LLM_TIMEOUT_SECONDS=60
LLM_MAX_RETRIES=0
APP_PRIVATE_LLM_ENABLED=false
```

Process environment variables override `.env` values. Missing configuration or disabled external access produces an explicit unavailable state. The selected split extractor permits one bounded validation-feedback retry in addition to configured transport retries.

**Credentials, an enable flag and a consent checkbox do not authorize private-data transmission.** Arbitrary uploads remain blocked from hosted inference unless a separately reviewed server permission approves the exact payload and destination. Built-in synthetic fixtures have a distinct authorization path.

See [provider configuration](docs/LLM_PROVIDER_SETUP.md) and [deployment instructions](docs/STREAMLIT_DEPLOYMENT.md) for exact settings and platform secrets.

## Evaluation and limitations

The original corpus contains **100 conversations and 790 utterances**, partitioned into **80 development / 20 held-out calls** with similarity groups kept together. Development labels use documented weak supervision. Held-out labels were owner-annotated with AI assistance, and rubric decisions evolved during annotation. Real-dataset results are therefore exploratory, not an independent blind benchmark.

A separate synthetic benchmark contains **40 development and 85 frozen evaluation conversations**. Its reference labels are authored expectations, not independently human-reviewed gold. The following results refer only to that synthetic evaluation:

| Method / endpoint | Precision | Conditional recall | F1 | Binary coverage | End-to-end positive detection |
|---|---:|---:|---:|---:|---:|
| Regex / agent profanity | 1.000 | 0.900 | 0.947 | 85/85 | 90.0% |
| Regex / customer profanity | 1.000 | 0.682 | 0.811 | 85/85 | 68.2% |
| Regex / privacy | 0.917 | 0.550 | 0.688 | 80/80 | 55.0% |
| Detoxify / agent profanity | 1.000 | 0.950 | 0.974 | 85/85 | 95.0% |
| Detoxify / customer profanity | 1.000 | 0.818 | 0.900 | 85/85 | 81.8% |
| NLI / privacy | 0.621 | 0.900 | 0.735 | 80/80 | 90.0% |
| Split LLM / agent profanity | 1.000 | 1.000 | 1.000 | 85/85 | 100.0% |
| Split LLM / customer profanity | 1.000 | 0.773 | 0.872 | 85/85 | 77.3% |
| Split LLM / privacy | 0.800 | 0.800 | 0.800 | 67/80 | 40.0% |

Profanity support is 20 agent-positive and 22 customer-positive cases. Privacy has 20 positive, 60 negative and 5 ambiguous references; ambiguous references are excluded from binary metrics and reported separately. The split LLM results use OpenRouter GPT-4.1 Mini.

Conditional metrics score valid binary predictions. End-to-end positive detection divides true positives by **all reference positives**, including those with abstentions or failures. Unavailable outputs are never treated as negatives.

Important limitations:

- NLI produced **11 privacy false positives** and returned Ambiguous for none of the five ambiguity references.
- Split LLM privacy had **11 validation failures** and **2 binary abstentions**, detecting only **8/20 positives** end to end.
- Full-corpus NLI inference flagged 91/100 calls for privacy review. This is an over-alerting concern, not violation prevalence or accuracy.
- Structural evidence validation does not establish independent semantic correctness.
- No private-dataset LLM evaluation was performed because external processing was unauthorized.

The [comparative report](docs/FINAL_COMPARATIVE_EVALUATION_REPORT.md) includes confusion counts, common-success subsets, latency, resource usage, costs and negative findings. Synthetic and real-dataset results remain separate. None of these models is certified for autonomous compliance decisions.

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m compileall -q app.py cloud_app.py src scripts tests
python -m scripts.check_public_files
```

The current Windows regression suite passed **222 tests**. Clean Linux source-only startup and genuine inference were verified separately without private data or fitted artifacts. Tests cover input validation, chronology, evidence integrity, metrics, model availability, provider failures, consent and Streamlit workflows. Hosted inference is measured separately from mocked provider responses in UI tests.

Saved evaluation artifacts deliberately refuse overwrite. Do not rerun frozen evaluations to tune models against already exposed examples.

## Deployment

For Streamlit Community Cloud, select repository `HChandramania/fatakpay-assignment`, branch `main`, and entrypoint **`cloud_app.py`**. Configure provider credentials in platform secrets using [the exact TOML example](.streamlit/secrets.toml.example). Set `APP_PROVISION_PUBLIC_MODELS=true` to authorize on-demand public-model downloads. Page startup loads no classifiers; the ordinary Regex, Machine learning and LLM choices use the selected deployable engines. Profanity-only and privacy-only ML requests load only their respective model.

The repository's private visibility is preserved; evaluator access must be granted by the owner. **A deployed Streamlit URL and hosted model/resource fit have not been verified.** Docker is optional.

Follow the [deployment guide](docs/STREAMLIT_DEPLOYMENT.md) for exact TOML secrets, native Python hosting and resource checks.

## Data protection

- Raw customer conversations, annotations, private Call ID findings, credentials and privately fitted models are excluded from Git.
- Uploads and results stay in session memory rather than intentional disk persistence or shared result caches.
- Streamlit telemetry is disabled; external consent resets when the input changes.
- Do not upload real sensitive customer data to a public demonstration.
- Private baseline weights require trusted, approved provisioning and hash verification. Public pretrained resources are provisioned separately from source delivery.

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | Streamlit review interface |
| `cloud_app.py` | Community Cloud entrypoint and explicit public-model provisioning |
| `src/` | Validation, detectors, model inference, provider transport and aggregation |
| `scripts/` | Model setup, local analysis, evaluation and release verification |
| `tests/` | Synthetic regression and application tests |
| `docs/` | Rubric, technical design, evaluation and deployment documentation |
| `results/public/` | Privacy-safe aggregate results |
| `output/` | Technical reports and submission archives |

## Documentation and deliverables

- [Technical report PDF](output/pdf/technical_report_phase10.pdf)
- [Comparative evaluation](docs/FINAL_COMPARATIVE_EVALUATION_REPORT.md)
- [Assignment requirements audit](docs/FINAL_ASSIGNMENT_REQUIREMENTS_AUDIT.md)
- [Annotation rubric](docs/ANNOTATION_GUIDELINES_V3.md)
- [Deployment guide](docs/STREAMLIT_DEPLOYMENT.md)
- [Source submission archive](output/release/submission_phase10.zip)
- [Product requirements](PRD.md) and [technical requirements](TRD.md)
