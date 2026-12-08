"""Run release-r1 LLM inference only on the independent synthetic Phase 8 benchmark."""
from __future__ import annotations

import json
import os
from pathlib import Path
from time import sleep

from scripts.evaluate_phase8 import metrics
from src.llm_release import infer
from src.llm_runtime import Settings
from src.local_settings import configuration
from src.partition import digest


def main() -> None:
    root = Path("results/private")
    public = Path("results/public/phase8_llm_synthetic_evaluation.json")
    private = root / "phase8_llm_synthetic_evaluation.json"
    if public.exists() or private.exists():
        raise ValueError("PHASE8_LLM_EXISTS_NO_RERUN")

    benchmark = json.loads((root / "phase8_synthetic_benchmark.json").read_text())
    cases = [case for case in benchmark["cases"] if case["partition"] == "evaluation"]

    os.environ["LLM_PROVIDER"] = "groq"
    os.environ["LLM_MODEL"] = "openai/gpt-oss-20b"
    os.environ["LLM_EXTERNAL_ENABLED"] = "true"

    try:
        settings = Settings.from_env(configuration())
    except (ValueError, TypeError):
        report = {"status": "blocked", "reason": "INVALID_ENVIRONMENT_CONFIGURATION", "evaluation_cases": len(cases), "private_calls_sent": 0}
        private.write_text(json.dumps(report, indent=2), encoding="utf-8")
        public.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return

    permission = {
        "owner_authorized": True,
        "deidentification_reviewed": True,
        "provider": settings.provider.provider,
        "base_url": settings.provider.base_url,
        "model": settings.provider.model,
        "approved_payload_sha256": [digest(case["call"]) for case in cases],
        "approved_by": "owner_synthetic_only_instruction",
        "reference": "Independent authored Phase 8 synthetic benchmark; no private inputs",
        "deidentification_reference": "Synthetic-only text with no source-corpus data",
    }

    records = []
    stop = None
    for index, case in enumerate(cases):
        if index:
            sleep(1)
        response = infer(case["call"], settings, permission)
        records.append({
            "case_id": case["case_id"],
            "truth": case["labels"],
            "status": response["status"],
            "error": response.get("error"),
            "labels": response.get("result", {}).get("labels") if response["status"] == "ok" else None,
            "attempts": response.get("attempts"),
            "latency_ms": response.get("latency_ms"),
            "usage": response.get("usage"),
        })
        if response["status"] == "unavailable" and response.get("error") in (
            "AUTHENTICATION_FAILED", "ACCESS_DENIED", "MODEL_OR_ROUTE_NOT_FOUND",
            "PROVIDER_CREDIT_REQUIRED", "MISSING_CREDENTIALS_OR_MODEL",
        ):
            stop = response.get("error")
            break

    endpoints = ("agent_profanity", "customer_profanity", "privacy_violation")
    measured = {}
    for endpoint in endpoints:
        eligible = [record for record in records if record["truth"][endpoint] in ("present", "absent")]
        truth = [record["truth"][endpoint] for record in eligible]
        predicted = [record["labels"][endpoint] if record["labels"] else "unavailable" for record in eligible]
        statuses = []
        for record in eligible:
            error = record.get("error")
            if error == "OUTPUT_VALIDATION_FAILED":
                statuses.append("validation_failure")
            elif error == "PROVIDER_GENERATION_FAILED":
                statuses.append("provider_error")
            elif record["status"] == "unavailable" and error:
                statuses.append("provider_failure")
            elif record["status"] == "ok":
                statuses.append("success")
            else:
                statuses.append("unavailable")
        measured[endpoint] = metrics(truth, predicted, statuses)

    report = {
        "status": "complete" if len(records) == len(cases) else "blocked",
        "reason": stop,
        "private_calls_sent": 0,
        "evaluation_cases": len(cases),
        "completed_cases": len(records),
        "model": settings.provider.model,
        "provider": settings.provider.provider,
        "benchmark_sha256": benchmark["benchmark_sha256"],
        "methods": {"llm": measured},
        "limitations": [
            "Synthetic labels are authored expectations, not human-reviewed gold.",
            "Unvalidated or unavailable predictions are excluded from semantic accuracy and reported explicitly.",
            "No private data or held-out real calls were transmitted.",
        ],
    }
    private.write_text(json.dumps({"report": report, "records": records}, indent=2), encoding="utf-8")
    public.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
