"""Evaluate Detoxify locally with development-only synthetic threshold selection."""
from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter

from detoxify import Detoxify

from scripts.annotate import load_sources_partition
from scripts.evaluate_phase8 import metrics
from src.detection import ENDPOINTS


def scores(model, call: list[dict]) -> list[dict]:
    texts = [turn["text"] for turn in call]
    raw = model.predict(texts)
    return [
        {
            "toxicity": float(raw["toxicity"][i]),
            "severe_toxicity": float(raw["severe_toxicity"][i]),
            "obscene": float(raw["obscene"][i]),
            "threat": float(raw["threat"][i]),
            "insult": float(raw["insult"][i]),
            "identity_attack": float(raw["identity_attack"][i]),
        }
        for i in range(len(texts))
    ]


def call_labels(model, call: list[dict], threshold: float) -> dict[str, str]:
    labels = {"agent_profanity": "absent", "customer_profanity": "absent", "privacy_violation": "absent"}
    for turn, values in zip(call, scores(model, call)):
        combined = max(values["toxicity"], values["obscene"], values["insult"], values["threat"], values["severe_toxicity"])
        if combined >= threshold:
            endpoint = "agent_profanity" if turn["speaker"] == "Agent" else "customer_profanity"
            labels[endpoint] = "present"
    return labels


def select_threshold(model, cases: list[dict]) -> tuple[float, dict]:
    candidates = []
    for threshold_steps in range(10, 91, 5):
        threshold = threshold_steps / 100
        rows = []
        for case in cases:
            predicted = call_labels(model, case["call"], threshold)
            rows.append((case["labels"], predicted))
        endpoint_metrics = {}
        total_f1 = 0.0
        for endpoint in ("agent_profanity", "customer_profanity"):
            result = metrics([row[0][endpoint] for row in rows], [row[1][endpoint] for row in rows])
            endpoint_metrics[endpoint] = result
            total_f1 += result["f1"] or 0.0
        candidates.append({"threshold": threshold, "mean_positive_f1": total_f1 / 2, "metrics": endpoint_metrics})
    selected = max(candidates, key=lambda item: item["mean_positive_f1"])
    return selected["threshold"], selected


def main() -> None:
    root = Path("results/private")
    benchmark = json.loads((root / "phase8_synthetic_benchmark.json").read_text())
    model = Detoxify("original", device="cpu")

    development = [case for case in benchmark["cases"] if case["partition"] == "development"]
    threshold, selection = select_threshold(model, development)

    evaluation = [case for case in benchmark["cases"] if case["partition"] == "evaluation"]
    latencies = []
    predictions = {}
    for case in evaluation:
        started = perf_counter()
        predicted = call_labels(model, case["call"], threshold)
        latencies.append((perf_counter() - started) * 1000)
        predictions[case["case_id"]] = {"truth": case["labels"], "labels": predicted}

    synthetic_report = {
        "method": "detoxify_original",
        "threshold": threshold,
        "threshold_selection": "synthetic Phase 8 development only",
        "development_cases": len(development),
        "evaluation_cases": len(evaluation),
        "latency_median_ms": sorted(latencies)[len(latencies) // 2],
        "latency_runs": len(latencies),
    }
    for endpoint in ("agent_profanity", "customer_profanity"):
        truth = [item["truth"][endpoint] for item in predictions.values()]
        predicted = [item["labels"][endpoint] for item in predictions.values()]
        synthetic_report[endpoint] = metrics(truth, predicted)

    public_benchmark = Path("results/public/phase8_synthetic_evaluation.json")
    benchmark_report = json.loads(public_benchmark.read_text())
    benchmark_report["methods"]["phase8_toxicity"] = {
        "agent_profanity": synthetic_report["agent_profanity"],
        "customer_profanity": synthetic_report["customer_profanity"],
    }
    benchmark_report["latency_ms"]["phase8_toxicity"] = {
        "median": synthetic_report["latency_median_ms"],
        "runs": synthetic_report["latency_runs"],
    }
    benchmark_report["toxicity_threshold"] = threshold
    public_benchmark.write_text(json.dumps(benchmark_report, indent=2), encoding="utf-8")

    manifest = json.loads((root / "partition_v1.json").read_text())
    test_rows = [row for row in manifest["records"] if row["partition"] == "test"]
    calls = load_sources_partition(Path("loan-collection-conversational-data"), test_rows)
    test = json.loads((root / "annotations/test/session.json").read_text())
    original_predictions = {}
    original_latencies = []
    for row in test_rows:
        annotation = test["annotations"].get(row["call_id"])
        if not annotation:
            continue
        started = perf_counter()
        predicted = call_labels(model, calls[row["call_id"]], threshold)
        original_latencies.append((perf_counter() - started) * 1000)
        original_predictions[row["call_id"]] = {"truth": annotation["labels"], "labels": predicted}

    original_report = {
        "evaluation_design": "Exploratory Detoxify on unchanged owner-AI-assisted test partition",
        "test_calls": len(original_predictions),
        "test_groups": len({row["group_id"] for row in test_rows}),
        "model_name": "unitary/toxic-bert original",
        "threshold": threshold,
        "threshold_source": "synthetic Phase 8 development partition",
        "latency_median_ms": sorted(original_latencies)[len(original_latencies) // 2] if original_latencies else None,
        "latency_runs": len(original_latencies),
    }
    for endpoint in ("agent_profanity", "customer_profanity"):
        truth = [item["truth"][endpoint] for item in original_predictions.values()]
        predicted = [item["labels"][endpoint] for item in original_predictions.values()]
        original_report[endpoint] = metrics(truth, predicted)

    (root / "phase8_toxicity_synthetic_predictions.json").write_text(
        json.dumps(predictions, indent=2),
        encoding="utf-8",
    )
    (root / "phase8_toxicity_original_predictions.json").write_text(
        json.dumps(original_predictions, indent=2),
        encoding="utf-8",
    )
    Path("results/public/phase8_toxicity_original_evaluation.json").write_text(
        json.dumps(original_report, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({"selected_threshold": threshold, "synthetic": synthetic_report, "original": original_report}, indent=2))


if __name__ == "__main__":
    main()
