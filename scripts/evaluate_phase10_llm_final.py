"""Freeze and evaluate the development-selected split LLM on the Phase 10 evaluation set."""
from __future__ import annotations

import json
import os
import statistics
import time
from collections import Counter
from pathlib import Path

from src.annotations import atomic_json
from src.evaluation import metrics
from src.llm_phase10_split import validate_profanity_quotes
from src.llm_runtime import Settings
from src.local_settings import configuration
from src.partition import digest
from src.phase10_benchmark import ENDPOINTS
from scripts.evaluate_phase10_llm_split import _request, _status

ROOT = Path("results/private")
FROZEN = ROOT / "phase10_synthetic_benchmark.json"
DETECTORS = ROOT / "phase10_detector_predictions_v2.json"
PRIVATE = ROOT / "phase10_llm_synthetic_evaluation.json"
PUBLIC = Path("results/public/phase10_llm_synthetic_evaluation.json")
MODEL = "openai/gpt-4.1-mini"
INPUT_RATE = 0.40
OUTPUT_RATE = 1.60
STRICT_SMOKE = {
    "status": "ok",
    "latency_ms": 1364.1045,
    "usage": {"prompt_tokens": 48, "completion_tokens": 6, "total_tokens": 54},
    "estimated_cost_usd": 0.0000288,
}


def _latency(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"runs": 0, "median_ms": None, "p95_ms": None}
    return {
        "runs": len(ordered),
        "median_ms": float(statistics.median(ordered)),
        "p95_ms": float(ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]),
    }


def _endpoint_metrics(records: list[dict], endpoint: str) -> dict:
    task = "privacy" if endpoint == "privacy_violation" else "profanity"
    eligible = [row for row in records if row["truth"][endpoint] in ("present", "absent")]
    labels = [row["labels"][endpoint] for row in eligible]
    return metrics(
        [row["truth"][endpoint] for row in eligible],
        labels,
        [_status(row["tasks"][task]) for row in eligible],
    )


def _common_metrics(
    cases: list[dict],
    records: dict[str, dict],
    baseline: dict[str, dict],
    endpoint: str,
    baseline_method: str,
) -> dict:
    selected = [
        case for case in cases
        if case["partition"] == "evaluation"
        and case["labels"][endpoint] in ("present", "absent")
        and records[case["case_id"]]["labels"][endpoint] in ("present", "absent")
        and baseline[case["case_id"]][baseline_method][endpoint] in ("present", "absent")
    ]
    truth = [case["labels"][endpoint] for case in selected]
    return {
        "calls": len(selected),
        "llm": metrics(
            truth,
            [records[case["case_id"]]["labels"][endpoint] for case in selected],
        ),
        baseline_method: metrics(
            truth,
            [baseline[case["case_id"]][baseline_method][endpoint] for case in selected],
        ),
    }


def main() -> None:
    if PRIVATE.exists() or PUBLIC.exists():
        raise ValueError("PHASE10_LLM_EVALUATION_EXISTS_NO_OVERWRITE")
    benchmark = json.loads(FROZEN.read_text(encoding="utf-8"))
    cases = [case for case in benchmark["cases"] if case["partition"] == "evaluation"]
    baseline_artifact = json.loads(DETECTORS.read_text(encoding="utf-8"))
    baseline = {
        case_id: value["methods"]
        for case_id, value in baseline_artifact.items()
    }
    os.environ.update({
        "LLM_PROVIDER": "openrouter",
        "LLM_MODEL": MODEL,
        "LLM_BASE_URL": "https://openrouter.ai/api/v1",
        "LLM_EXTERNAL_ENABLED": "true",
        "LLM_MAX_RETRIES": "0",
        "LLM_TIMEOUT_SECONDS": "60",
        "LLM_INPUT_USD_PER_MILLION": str(INPUT_RATE),
        "LLM_OUTPUT_USD_PER_MILLION": str(OUTPUT_RATE),
    })
    settings = Settings.from_env(configuration())
    approved_hashes = [digest(case["call"]) for case in cases]
    permission = {
        "owner_authorized": True,
        "deidentification_reviewed": True,
        "provider": settings.provider.provider,
        "base_url": settings.provider.base_url,
        "model": settings.provider.model,
        "approved_payload_sha256": approved_hashes,
        "approved_by": "owner_synthetic_only_instruction",
        "reference": "Phase 10 frozen synthetic evaluation partition only",
        "deidentification_reference": "Synthetic authored fixtures; no source corpus content",
    }

    records = []
    task_latency = {"profanity": [], "privacy": []}
    task_tokens = {task: Counter() for task in task_latency}
    task_cost = Counter()
    for index, case in enumerate(cases):
        if index:
            time.sleep(0.5)
        tasks = {}
        for task in ("profanity", "privacy"):
            result = _request(case["call"], task, settings, permission)
            tasks[task] = result
            if isinstance(result.get("latency_ms"), (int, float)):
                task_latency[task].append(float(result["latency_ms"]))
            for key, value in (result.get("usage") or {}).items():
                if isinstance(value, int):
                    task_tokens[task][key] += value
            task_cost[task] += result.get("estimated_cost_usd") or 0
        if tasks["profanity"]["status"] == "ok":
            validate_profanity_quotes(tasks["profanity"]["result"], case["call"])
        labels = {
            "agent_profanity": tasks["profanity"]["result"]["labels"]["agent_profanity"] if tasks["profanity"]["status"] == "ok" else "unavailable",
            "customer_profanity": tasks["profanity"]["result"]["labels"]["customer_profanity"] if tasks["profanity"]["status"] == "ok" else "unavailable",
            "privacy_violation": tasks["privacy"]["result"]["labels"]["privacy_violation"] if tasks["privacy"]["status"] == "ok" else "unavailable",
        }
        records.append({
            "case_id": case["case_id"],
            "truth": case["labels"],
            "labels": labels,
            "tasks": tasks,
        })

    report = {
        "status": "complete",
        "provider": "openrouter",
        "model": MODEL,
        "benchmark_sha256": benchmark["sha256"],
        "development_selected": True,
        "evaluation_cases": len(cases),
        "human_gold": False,
        "strict_structured_output_smoke": STRICT_SMOKE,
        "configuration": {
            "temperature": 0,
            "max_validation_feedback_retries": 1,
            "schema_requests_per_call": 2,
            "input_usd_per_million": INPUT_RATE,
            "output_usd_per_million": OUTPUT_RATE,
            "rate_source": "OpenRouter GPT-4.1 Mini official model page, checked 2026-12-07",
        },
        "class_support": {
            endpoint: dict(Counter(case["labels"][endpoint] for case in cases))
            for endpoint in ENDPOINTS
        },
        "methods": {
            "llm_phase10_split": {
                endpoint: _endpoint_metrics(records, endpoint)
                for endpoint in ENDPOINTS
            }
        },
        "tasks": {
            task: {
                "statuses": dict(Counter(row["tasks"][task]["status"] for row in records)),
                "errors": dict(Counter(row["tasks"][task].get("error", "NONE") for row in records)),
                "first_attempt_validation_rate": sum(
                    bool(row["tasks"][task].get("attempt_history"))
                    and row["tasks"][task]["attempt_history"][0]["status"] == "validated"
                    for row in records
                ) / len(records),
                "final_validation_rate": sum(row["tasks"][task]["status"] == "ok" for row in records) / len(records),
                "validation_retries": sum(
                    max(0, row["tasks"][task].get("attempts", 0) - 1)
                    for row in records
                ),
                "latency": _latency(task_latency[task]),
                "tokens": dict(task_tokens[task]),
                "estimated_cost_usd": task_cost[task],
            }
            for task in task_latency
        },
        "common_success_subsets": {
            "agent_profanity": _common_metrics(
                cases, {row["case_id"]:row for row in records}, baseline,
                "agent_profanity", "detoxify_phase10_selected",
            ),
            "customer_profanity": _common_metrics(
                cases, {row["case_id"]:row for row in records}, baseline,
                "customer_profanity", "detoxify_phase10_selected",
            ),
            "privacy_violation": _common_metrics(
                cases, {row["case_id"]:row for row in records}, baseline,
                "privacy_violation", "ml_nli_privacy",
            ),
        },
        "total_tokens": {
            key: sum(task_tokens[task][key] for task in task_tokens)
            for key in ("prompt_tokens", "completion_tokens", "total_tokens")
        },
        "estimated_cost_usd": sum(task_cost.values()),
        "limitations": [
            "Only independently authored synthetic evaluation calls were sent; no original/private conversation was transmitted.",
            "All expected labels are authored synthetic expectations, not human-reviewed gold.",
            "Provider failures and validation failures remain unscored rather than negative; end-to-end positive detection includes them in the reference-positive denominator.",
        ],
    }
    atomic_json(PRIVATE, {"report": report, "records": records})
    atomic_json(PUBLIC, report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
