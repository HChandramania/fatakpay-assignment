"""Evaluate the separate Phase 8 embedding experiment on synthetic and exploratory holdout data."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from time import perf_counter

import joblib

from scripts.annotate import load_sources_partition
from scripts.evaluate_phase8 import metrics
from src.annotations import validate_annotation
from src.detection import ENDPOINTS
from src.ml_phase8 import predict as embedding_predict


def main() -> None:
    root = Path("results/private")
    artifact = joblib.load("models/phase8_embedding.joblib")
    benchmark = json.loads((root / "phase8_synthetic_benchmark.json").read_text())
    cases = [case for case in benchmark["cases"] if case["partition"] == "evaluation"]

    latencies = []
    predictions = {}
    for case in cases:
        start = perf_counter()
        result = embedding_predict(case["call"], artifact)
        latencies.append((perf_counter() - start) * 1000)
        predictions[case["case_id"]] = {"truth": case["labels"], "labels": result["labels"]}

    synthetic_report = {
        "evaluation_cases": len(cases),
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "threshold": 0.5,
        "method": "phase8_embedding",
        "latency_median_ms": sorted(latencies)[len(latencies) // 2],
        "latency_runs": len(latencies),
    }

    for endpoint in ENDPOINTS:
        truth = [item["truth"][endpoint] for item in predictions.values()]
        predicted = [item["labels"][endpoint] for item in predictions.values()]
        synthetic_report[endpoint] = metrics(truth, predicted)

    public_benchmark = Path("results/public/phase8_synthetic_evaluation.json")
    report = json.loads(public_benchmark.read_text())
    report["methods"]["phase8_embedding"] = {
        endpoint: synthetic_report[endpoint] for endpoint in ENDPOINTS
    }
    report["latency_ms"]["phase8_embedding"] = {
        "median": synthetic_report["latency_median_ms"],
        "runs": synthetic_report["latency_runs"],
    }
    public_benchmark.write_text(json.dumps(report, indent=2), encoding="utf-8")

    manifest = json.loads((root / "partition_v1.json").read_text())
    test_rows = [row for row in manifest["records"] if row["partition"] == "test"]
    calls = load_sources_partition(Path("loan-collection-conversational-data"), test_rows)
    test = json.loads((root / "annotations/test/session.json").read_text())

    original_latencies = []
    original_predictions = {}
    for row in test_rows:
        call = calls[row["call_id"]]
        annotation = test["annotations"].get(row["call_id"])
        if not annotation:
            continue
        start = perf_counter()
        result = embedding_predict(call, artifact)
        original_latencies.append((perf_counter() - start) * 1000)
        original_predictions[row["call_id"]] = {"truth": annotation["labels"], "labels": result["labels"]}

    original_report = {
        "evaluation_design": "Exploratory Phase 8 embedding on the unchanged owner-AI-assisted test partition",
        "test_calls": len(original_predictions),
        "test_groups": len({row["group_id"] for row in test_rows}),
        "method": "phase8_embedding",
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "latency_median_ms": sorted(original_latencies)[len(original_latencies) // 2] if original_latencies else None,
        "latency_runs": len(original_latencies),
    }
    for endpoint in ENDPOINTS:
        truth = [item["truth"][endpoint] for item in original_predictions.values()]
        predicted = [item["labels"][endpoint] for item in original_predictions.values()]
        original_report[endpoint] = metrics(truth, predicted)

    (root / "phase8_embedding_original_predictions.json").write_text(
        json.dumps(original_predictions, indent=2),
        encoding="utf-8",
    )
    (root / "phase8_embedding_synthetic_predictions.json").write_text(
        json.dumps(predictions, indent=2),
        encoding="utf-8",
    )
    Path("results/public/phase8_embedding_original_evaluation.json").write_text(
        json.dumps(original_report, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({"synthetic": synthetic_report, "original": original_report}, indent=2))


if __name__ == "__main__":
    main()
