"""Compare bounded hosted LLM candidates on the frozen synthetic development set only."""
from __future__ import annotations

import json
import os
import statistics
import time
from collections import Counter
from pathlib import Path

from scripts.evaluate_phase8 import metrics
from src.annotations import atomic_json
from src.llm_release import infer
from src.llm_runtime import Settings
from src.local_settings import configuration
from src.partition import digest
from src.phase10_benchmark import ENDPOINTS
from src.evaluation import metrics as endpoint_metrics

ROOT = Path("results/private")
FROZEN = ROOT / "phase10_synthetic_benchmark.json"
PRIVATE = ROOT / "phase10_llm_development_v1.json"
PUBLIC = Path("results/public/phase10_llm_development_v1.json")
MODELS = (
    ("groq", "openai/gpt-oss-20b", 0.17, 0.36),
    ("openrouter", "openai/gpt-4.1-mini", 0.40, 1.60),
)


def _failure_status(record: dict) -> str:
    if record["status"] == "ok":
        return "success"
    if record.get("error") == "OUTPUT_VALIDATION_FAILED":
        return "validation_failure"
    if record.get("error") in ("PROVIDER_GENERATION_FAILED", "CONNECTION_OR_TIMEOUT"):
        return "provider_error"
    if record["status"] == "unavailable":
        return "provider_failure"
    return "validation_failure"


def _metrics(records: list[dict], endpoint: str) -> dict:
    eligible = [row for row in records if row["truth"][endpoint] in ("present", "absent")]
    predictions = [
        row["labels"][endpoint] if row.get("labels") else "unavailable"
        for row in eligible
    ]
    return endpoint_metrics(
        [row["truth"][endpoint] for row in eligible],
        predictions,
        [_failure_status(row) for row in eligible],
    )


def _latency(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"runs": 0, "median_ms": None, "p95_ms": None}
    return {
        "runs": len(ordered),
        "median_ms": float(statistics.median(ordered)),
        "p95_ms": float(ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]),
    }


def main() -> None:
    if PRIVATE.exists() or PUBLIC.exists():
        raise ValueError("PHASE10_LLM_DEVELOPMENT_ARTIFACT_EXISTS_NO_OVERWRITE")
    benchmark = json.loads(FROZEN.read_text(encoding="utf-8"))
    cases = [case for case in benchmark["cases"] if case["partition"] == "development"]
    approved_hashes = [digest(case["call"]) for case in cases]
    outputs = {}

    for provider, model, input_rate, output_rate in MODELS:
        os.environ.update({
            "LLM_PROVIDER": provider,
            "LLM_MODEL": model,
            "LLM_EXTERNAL_ENABLED": "true",
            "LLM_MAX_RETRIES": "1",
            "LLM_TIMEOUT_SECONDS": "60",
            "LLM_INPUT_USD_PER_MILLION": str(input_rate),
            "LLM_OUTPUT_USD_PER_MILLION": str(output_rate),
        })
        settings = Settings.from_env(configuration())
        permission = {
            "owner_authorized": True,
            "deidentification_reviewed": True,
            "provider": settings.provider.provider,
            "base_url": settings.provider.base_url,
            "model": settings.provider.model,
            "approved_payload_sha256": approved_hashes,
            "approved_by": "owner_synthetic_only_instruction",
            "reference": "Phase 10 frozen synthetic development partition only",
            "deidentification_reference": "Synthetic authored fixtures; no source corpus content",
        }
        rows = []
        latencies = []
        usage = Counter()
        cost = 0.0
        errors = Counter()
        for index, case in enumerate(cases):
            if index:
                time.sleep(0.5)
            result = infer(case["call"], settings, permission)
            latency = result.get("latency_ms")
            if isinstance(latency, (int, float)):
                latencies.append(float(latency))
            for key, value in (result.get("usage") or {}).items():
                if isinstance(value, int):
                    usage[key] += value
            if isinstance(result.get("estimated_cost_usd"), (int, float)):
                cost += float(result["estimated_cost_usd"])
            errors[result.get("error", "NONE")] += 1
            rows.append({
                "case_id": case["case_id"],
                "truth": case["labels"],
                "status": result["status"],
                "error": result.get("error"),
                "labels": result.get("result", {}).get("labels") if result["status"] == "ok" else None,
                "latency_ms": latency,
                "attempts": result.get("attempts", 0),
                "attempt_history": result.get("attempt_history", []),
                "usage": result.get("usage", {}),
            })
        outputs[provider + ":" + model] = {
            "records": rows,
            "configuration": {
                "provider": provider,
                "model": model,
                "attempt_limit": 2,
                "temperature": 0,
                "strict_schema": True,
                "development_cases": len(cases),
                "benchmark_sha256": benchmark["sha256"],
                "rate_source": "Official provider model pages checked 2026-12-07",
                "input_usd_per_million": input_rate,
                "output_usd_per_million": output_rate,
            },
            "metrics": {endpoint: _metrics(rows, endpoint) for endpoint in ENDPOINTS},
            "latency": _latency(latencies),
            "totals": {
                "statuses": dict(Counter(row["status"] for row in rows)),
                "errors": dict(errors),
                "attempt_count": sum(row["attempts"] for row in rows),
                "validation_retries": sum(
                    max(0, row["attempts"] - 1) for row in rows
                ),
                "first_attempt_validation_rate": (
                    sum(bool(row["attempt_history"]) and row["attempt_history"][0].get("status") == "validated" for row in rows) / len(rows)
                    if rows else None
                ),
                "final_validation_rate": sum(row["status"] == "ok" for row in rows) / len(rows) if rows else None,
                "tokens": dict(usage),
                "estimated_cost_usd": cost,
            },
        }

    public = {
        "status": "complete",
        "evaluation_partition": "Phase 10 synthetic development only",
        "benchmark_sha256": benchmark["sha256"],
        "human_gold": False,
        "models": {
            name: {key: value for key, value in result.items() if key != "records"}
            for name, result in outputs.items()
        },
        "selection_policy": "Use development-only results; final evaluation cases were not opened or transmitted by this run.",
        "limitations": [
            "All payloads were independently authored synthetic scenarios; no private or original conversation was sent.",
            "Unvalidated/unavailable outputs are excluded from conditional metrics, separately counted, and lower end-to-end positive detection.",
            "Provider-reported usage and model-page list rates are estimates, not invoices.",
        ],
    }
    atomic_json(PRIVATE, outputs)
    atomic_json(PUBLIC, public)
    print(json.dumps(public, indent=2))


if __name__ == "__main__":
    main()
