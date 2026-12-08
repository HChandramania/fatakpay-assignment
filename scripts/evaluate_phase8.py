"""Freeze and evaluate an independent Phase 8 synthetic benchmark locally."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from time import perf_counter

import joblib

from src.annotations import atomic_json
from src.annotations_v3 import validate_result
from src.detection_v3 import rules as v3_rules
from src.detection_phase8 import rules as phase8_rules
from src.ml_v3 import predict as v3_ml_predict
from src.phase8_benchmark import challenges
from src.evaluation import metrics as endpoint_metrics

ENDPOINTS = ("agent_profanity", "customer_profanity", "privacy_violation")


def metrics(truth: list[str], predicted: list[str]) -> dict:
    return endpoint_metrics(truth, predicted)


def main() -> None:
    benchmark_path = Path("results/private/phase8_synthetic_benchmark.json")
    public_path = Path("results/public/phase8_synthetic_evaluation.json")
    if benchmark_path.exists() or public_path.exists():
        raise ValueError("PHASE8_BENCHMARK_EXISTS_NO_RERUN")

    cases = challenges()
    benchmark_path.parent.mkdir(parents=True, exist_ok=True)
    benchmark_payload = {
        "version": "phase8-synthetic-v1",
        "provenance": "independently authored synthetic fixtures; not human gold",
        "benchmark_sha256": None,
        "cases": cases,
    }
    canonical = json.dumps(cases, sort_keys=True, ensure_ascii=False).encode()
    benchmark_payload["benchmark_sha256"] = hashlib.sha256(canonical).hexdigest()
    atomic_json(benchmark_path, benchmark_payload)

    artifact = joblib.load("models/weak_tfidf_v3.joblib")
    predictions = {"benchmark_sha256": benchmark_payload["benchmark_sha256"], "methods": {}, "case_results": {}}
    latencies = {"v3_rules": [], "phase8_rules": [], "v3_ml": []}

    evaluation_cases = [case for case in cases if case["partition"] == "evaluation"]
    for case in evaluation_cases:
        call = case["call"]
        results = {}

        start = perf_counter()
        v3 = v3_rules(call)
        latencies["v3_rules"].append((perf_counter() - start) * 1000)
        results["v3_rules"] = v3

        start = perf_counter()
        improved = phase8_rules(call)
        latencies["phase8_rules"].append((perf_counter() - start) * 1000)
        results["phase8_rules"] = improved

        start = perf_counter()
        ml = v3_ml_predict(call, artifact)
        latencies["v3_ml"].append((perf_counter() - start) * 1000)
        results["v3_ml"] = ml

        results["llm"] = {
            "labels": dict.fromkeys(ENDPOINTS, "unavailable"),
            "reason": "No private or synthetic benchmark provider authorization run in this script",
        }
        predictions["case_results"][case["case_id"]] = {
            "truth": case["labels"],
            "methods": results,
            "synthetic": True,
        }

    method_names = ("v3_rules", "phase8_rules", "v3_ml", "llm")
    report = {
        "evaluation_design": "Independent frozen Phase 8 synthetic evaluation partition; no private calls",
        "benchmark_sha256": benchmark_payload["benchmark_sha256"],
        "development_cases": sum(c["partition"] == "development" for c in cases),
        "evaluation_cases": len(evaluation_cases),
        "class_support": {endpoint: dict(Counter(c["labels"][endpoint] for c in evaluation_cases)) for endpoint in ENDPOINTS},
        "methods": {},
        "latency_ms": {
            name: {
                "median": float(sorted(values)[len(values) // 2]) if values else None,
                "runs": len(values),
            }
            for name, values in latencies.items()
        },
        "llm": "Unavailable in this local script; hosted synthetic evaluation requires a separate explicitly authorized run",
        "limitations": [
            "Synthetic labels are independently authored expectations, not human-reviewed gold.",
            "The v3 ML model remains weakly trained and may miss unseen polite or paraphrased abuse.",
            "No private or held-out target label was used to author this benchmark.",
        ],
    }

    for method in method_names:
        report["methods"][method] = {}
        for endpoint in ENDPOINTS:
            truth = [predictions["case_results"][case["case_id"]]["truth"][endpoint] for case in evaluation_cases]
            predicted = [predictions["case_results"][case["case_id"]]["methods"][method]["labels"][endpoint] for case in evaluation_cases]
            report["methods"][method][endpoint] = metrics(truth, predicted)

    for case in evaluation_cases:
        for name, value in predictions["case_results"][case["case_id"]]["methods"].items():
            if name in ("v3_rules", "phase8_rules", "v3_ml"):
                call = case["call"]
                errors = validate_result(value, call)
                if errors:
                    raise ValueError("PHASE8_PREDICTION_VALIDATION_FAILED")

    private_path = Path("results/private/phase8_synthetic_evaluation.json")
    atomic_json(private_path, predictions)
    atomic_json(public_path, report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
