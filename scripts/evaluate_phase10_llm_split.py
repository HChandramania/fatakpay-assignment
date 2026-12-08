"""Development-only test of separate minimal LLM profanity/privacy extraction."""
from __future__ import annotations

import json
import os
import statistics
import time
from collections import Counter
from pathlib import Path

from src.annotations import atomic_json
from src.llm import check_permission
from src.llm_phase10_split import (
    ExtractionFailure,
    PRIVACY_PROMPT,
    PRIVACY_SCHEMA,
    PROFANITY_PROMPT,
    PROFANITY_SCHEMA,
    classify_privacy,
    classify_profanity,
    validate_profanity_quotes,
)
from src.llm_runtime import (
    ProviderFailure,
    Settings,
    check_config,
    complete,
    content,
    estimated_cost,
    format_request,
    token_usage,
)
from src.local_settings import configuration
from src.partition import digest
from src.phase10_benchmark import ENDPOINTS
from src.evaluation import metrics as endpoint_metrics

ROOT = Path("results/private")
FROZEN = ROOT / "phase10_synthetic_benchmark.json"
COMBINED = ROOT / "phase10_llm_development_v1.json"
PRIVATE = ROOT / "phase10_llm_split_development_v1.json"
PUBLIC = Path("results/public/phase10_llm_split_development_v1.json")
MODEL = "openai/gpt-4.1-mini"
INPUT_RATE = 0.40
OUTPUT_RATE = 1.60
MAX_ATTEMPTS = 2
MAX_COST_USD = 0.75
MAX_ATTEMPTS = 2


def _status(result: dict) -> str:
    if result["status"] == "ok":
        return "success"
    if result["status"] == "error":
        return "validation_failure"
    if result.get("error"):
        return "provider_failure"
    return "unavailable"


def _latency(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"runs": 0, "median_ms": None, "p95_ms": None}
    return {
        "runs": len(ordered),
        "median_ms": float(statistics.median(ordered)),
        "p95_ms": float(ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]),
    }


def _aggregate(records: list[dict]) -> dict:
    report = {}
    for task, endpoints in (
        ("profanity", ("agent_profanity", "customer_profanity")),
        ("privacy", ("privacy_violation",)),
    ):
        task_rows = [row for row in records if row["tasks"][task]["status"] == "ok"]
        statuses = Counter(row["tasks"][task]["status"] for row in records)
        errors = Counter(row["tasks"][task].get("error", "NONE") for row in records)
        result = {
            "statuses": dict(statuses),
            "errors": dict(errors),
            "first_attempt_validation_rate": sum(
                bool(row["tasks"][task]["attempt_history"])
                and row["tasks"][task]["attempt_history"][0]["status"] == "validated"
                for row in records
            ) / len(records),
            "final_validation_rate": len(task_rows) / len(records),
            "validation_retries": sum(
                max(0, row["tasks"][task]["attempts"] - 1) for row in records
            ),
            "latency": _latency([
                row["tasks"][task]["latency_ms"]
                for row in records
                if row["tasks"][task].get("latency_ms") is not None
            ]),
            "tokens": {
                key: sum(row["tasks"][task].get("usage", {}).get(key, 0) for row in records)
                for key in ("prompt_tokens", "completion_tokens", "total_tokens")
            },
            "estimated_cost_usd": sum(
                row["tasks"][task].get("estimated_cost_usd") or 0
                for row in records
            ),
            "metrics": {},
        }
        for endpoint in endpoints:
            truth = [row["truth"][endpoint] for row in records]
            predictions = [
                row["tasks"][task]["result"]["labels"][endpoint]
                if row["tasks"][task]["status"] == "ok"
                else "unavailable"
                for row in records
            ]
            endpoint_statuses = [_status(row["tasks"][task]) for row in records]
            result["metrics"][endpoint] = endpoint_metrics(truth, predictions, endpoint_statuses)
        report[task] = result
    return report


def main() -> None:
    if PRIVATE.exists() or PUBLIC.exists():
        raise ValueError("PHASE10_LLM_SPLIT_ARTIFACT_EXISTS_NO_OVERWRITE")
    benchmark = json.loads(FROZEN.read_text(encoding="utf-8"))
    cases = [case for case in benchmark["cases"] if case["partition"] == "development"]
    prior = json.loads(COMBINED.read_text(encoding="utf-8"))
    combined_name = "openrouter:openai/gpt-4.1-mini"
    combined_records = {
        row["case_id"]: row for row in prior[combined_name]["records"]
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
    permission = {
        "owner_authorized": True,
        "deidentification_reviewed": True,
        "provider": settings.provider.provider,
        "base_url": settings.provider.base_url,
        "model": settings.provider.model,
        "approved_payload_sha256": [digest(case["call"]) for case in cases],
        "approved_by": "owner_synthetic_only_instruction",
        "reference": "Phase 10 frozen synthetic development partition only",
        "deidentification_reference": "Synthetic authored fixtures; no source corpus content",
    }

    records = []
    spent = 0.0
    for index, case in enumerate(cases):
        if index:
            time.sleep(0.5)
        tasks = {}
        for task in ("profanity", "privacy"):
            result = _request(case["call"], task, settings, permission)
            tasks[task] = result
            spent += result.get("estimated_cost_usd") or 0
            if spent > MAX_COST_USD:
                raise ValueError("PHASE10_LLM_SPLIT_COST_LIMIT_EXCEEDED")
        labels = {
            "agent_profanity": tasks["profanity"]["result"]["labels"]["agent_profanity"] if tasks["profanity"]["status"] == "ok" else "unavailable",
            "customer_profanity": tasks["profanity"]["result"]["labels"]["customer_profanity"] if tasks["profanity"]["status"] == "ok" else "unavailable",
            "privacy_violation": tasks["privacy"]["result"]["labels"]["privacy_violation"] if tasks["privacy"]["status"] == "ok" else "unavailable",
        }


        def _request(call: list[dict], task: str, settings: Settings,
                     permission: dict) -> dict:
            schema, prompt, max_tokens = TASKS[task]
            check_config(settings)
            check_permission(call, settings.provider, permission)
            body = format_request(
                settings.provider.model,
                schema,
                [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(call, ensure_ascii=False)},
                ],
                max_tokens,
            )
            history = []
            usage = Counter()
            latency = 0.0
            for attempt in range(MAX_ATTEMPTS):
                started = time.perf_counter()
                try:
                    response, provider_attempts = complete(settings, body)
                    latency += (time.perf_counter() - started) * 1000
                    for key, value in token_usage(response).items():
                        usage[key] += value
                    result = content(response)
                    parsed = (
                        classify_profanity(result, call)
                        if task == "profanity"
                        else classify_privacy(result, call)
                    )
                    if task == "profanity":
                        validate_profanity_quotes(parsed, call)
                    history.append({
                        "attempt": attempt + 1,
                        "status": "validated",
                        "provider_attempts": provider_attempts,
                    })
                    return {
                        "status": "ok",
                        "result": parsed,
                        "latency_ms": latency,
                        "attempts": attempt + 1,
                        "attempt_history": history,
                        "usage": dict(usage),
                        "estimated_cost_usd": estimated_cost(usage, settings),
                    }
                except ProviderFailure as error:
                    latency += (time.perf_counter() - started) * 1000
                    history.append({
                        "attempt": attempt + 1,
                        "status": "provider_failure",
                        "code": error.code,
                    })
                    return {
                        "status": "unavailable",
                        "error": error.code,
                        "latency_ms": latency,
                        "attempts": attempt + 1,
                        "attempt_history": history,
                        "usage": dict(usage),
                        "estimated_cost_usd": estimated_cost(usage, settings),
                    }
                except (ExtractionFailure, ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
                    latency += (time.perf_counter() - started) * 1000
                    code = error.code if isinstance(error, ExtractionFailure) else "OUTPUT_VALIDATION_FAILED"
                    history.append({"attempt": attempt + 1, "status": "validation_failure", "code": code})
                    if attempt + 1 == MAX_ATTEMPTS:
                        return {
                            "status": "error",
                            "error": "OUTPUT_VALIDATION_FAILED",
                            "validation_codes": [item["code"] for item in history],
                            "latency_ms": latency,
                            "attempts": attempt + 1,
                            "attempt_history": history,
                            "usage": dict(usage),
                            "estimated_cost_usd": estimated_cost(usage, settings),
                        }
                    body["messages"].append({
                        "role": "system",
                        "content": "Correct the previous output. Local validation codes: "
                        + code
                        + ". Return the complete required JSON. Use exact unique quotes and valid original speaker/utterance references. Do not invent events.",
                    })
            raise AssertionError("bounded validation loop exhausted unexpectedly")
        records.append({
            "case_id": case["case_id"],
            "truth": case["labels"],
            "labels": labels,
            "tasks": tasks,
        })

    split_metrics = _aggregate(records)
    comparison = {}
    for endpoint in ENDPOINTS:
        combined_labels = []
        for row in records:
            combined_result = combined_records[row["case_id"]].get("labels") or {}
            combined_labels.append(combined_result.get(endpoint, "unavailable"))
        split_labels = [row["labels"][endpoint] for row in records]
        truth = [row["truth"][endpoint] for row in records]
        eligible = [index for index, value in enumerate(truth) if value in ("present", "absent")]
        common = [
            index for index in eligible
            if combined_labels[index] in ("present", "absent")
            and split_labels[index] in ("present", "absent")
        ]
        comparison[endpoint] = {
            "combined_scored": sum(combined_labels[index] in ("present", "absent") for index in eligible),
            "split_scored": sum(split_labels[index] in ("present", "absent") for index in eligible),
            "common_success_calls": len(common),
            "combined_common_metrics": endpoint_metrics(
                [truth[index] for index in common],
                [combined_labels[index] for index in common],
            ),
            "split_common_metrics": endpoint_metrics(
                [truth[index] for index in common],
                [split_labels[index] for index in common],
            ),
        }
    report = {
        "status": "complete",
        "provider": "openrouter",
        "model": MODEL,
        "benchmark_sha256": benchmark["sha256"],
        "partition": "synthetic development only",
        "human_gold": False,
        "requests_per_call": 2,
        "temperature": 0,
        "strict_schema": True,
        "validation_feedback_retries": 1,
        "budget_limit_usd": MAX_COST_USD,
        "estimated_cost_usd": spent,
        "tasks": split_metrics,
        "comparison_with_combined_same_model": comparison,
        "selection_policy": "Compare task-specific split extraction against the combined schema on identical development calls; no frozen evaluation labels used.",
        "limitations": [
            "Only independently authored synthetic development calls were transmitted; no original/private conversation was sent.",
            "Model outputs are not human gold; exact quote/role/schema and v3 temporal validation are enforced locally.",
            "No model-authored final privacy label is accepted; Python derives chronology and privacy status.",
        ],
    }
    atomic_json(PRIVATE, {"report": report, "records": records})
    atomic_json(PUBLIC, report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
