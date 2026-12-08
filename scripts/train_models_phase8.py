"""Train separate local all-MiniLM Phase 8 development experiments."""
from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np

from scripts.annotate import load_sources_partition
from src.partition import validate_partition
from src.ml_phase8 import (
    MODEL_NAME,
    TASKS,
    event_utterance_data,
    load_encoder,
    pooled_utterance_data,
    select_embedding_model,
)


def main() -> None:
    target = Path("models/phase8_embedding.joblib")
    summary_path = Path("results/private/phase8_embedding_training.json")
    if target.exists() or summary_path.exists():
        raise ValueError("PHASE8_EMBEDDING_ARTIFACT_EXISTS_NO_RERUN")

    encoder, status = load_encoder()
    if status != "ready":
        raise ValueError("PHASE8_EMBEDDING_" + status.upper())

    root = Path("results/private")
    manifest = json.loads((root / "partition_v1.json").read_text())
    validate_partition(manifest)
    bundle = json.loads((root / "development_weak_v3.json").read_text())
    rows = [row for row in manifest["records"] if row["partition"] == "development"]
    calls = load_sources_partition(Path("loan-collection-conversational-data"), rows)

    started = perf_counter()
    models = {}
    summaries = {}
    data = pooled_utterance_data(calls, bundle["proposals"], rows)
    embeddings = encoder.encode(data["texts"], convert_to_numpy=True, show_progress_bar=False)
    model, report = select_embedding_model(embeddings, data["targets"], data["groups"])
    models["profanity"] = model
    summaries["profanity"] = {
        **report,
        "positive_utterances": int(sum(data["targets"])),
        "negative_utterances": int(len(data["targets"]) - sum(data["targets"])),
        "eligible_groups": len(set(data["groups"].tolist())),
    }

    for task in TASKS[1:]:
        data = event_utterance_data(calls, bundle["proposals"], rows, task)
        embeddings = encoder.encode(data["texts"], convert_to_numpy=True, show_progress_bar=False)
        model, report = select_embedding_model(embeddings, data["targets"], data["groups"])
        models[task] = model
        summaries[task] = {
            **report,
            "positive_utterances": int(sum(data["targets"])),
            "negative_utterances": int(len(data["targets"]) - sum(data["targets"])),
            "uncertain_utterances_excluded": data["uncertain_count"],
            "eligible_groups": len(set(data["groups"].tolist())),
        }

    encoder_dimension = int(np.asarray(embeddings).shape[1]) if len(data["texts"]) else 384
    artifact = {
        "status": "ready",
        "_encoder": encoder,
        "models": models,
        "threshold": 0.5,
        "model_name": MODEL_NAME,
        "manifest_fingerprint": manifest["fingerprint"],
        "methodology": "offline all-MiniLM-L6-v2 embeddings with grouped development logistic CV",
        "encoder_dimension": encoder_dimension,
    }
    joblib.dump(artifact, target)

    summary = {
        "status": "trained",
        "model_name": MODEL_NAME,
        "targets": summaries,
        "training_seconds": perf_counter() - started,
        "synthetic_training_examples": 0,
        "network_calls": "encoder loaded local_files_only",
        "heldout_labels_read": False,
    }
    (summary_path.parent / summary_path.name).write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "trained",
        "model_name": MODEL_NAME,
        "targets": summaries,
        "training_seconds": round(summary["training_seconds"], 3),
    }, indent=2))


if __name__ == "__main__":
    main()
