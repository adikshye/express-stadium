"""Reproducible evaluation runner for Express Stadium AI Review Classifier (LZ-12).

Runs the 16-rule Regex baseline on `evals/dataset.jsonl` (36 anonymized reviews),
computes Accuracy and macro F1 across the 4 taxonomy classes, and saves raw outputs
to `evals/raw/baseline_results.json`.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT_DIR / "evals" / "dataset.jsonl"
RAW_OUTPUT_PATH = ROOT_DIR / "evals" / "raw" / "baseline_results.json"

LABELS: List[str] = [
    "Качество еды",
    "Проблема с оплатой",
    "Персонал и очередь",
    "Ошибка приложения",
]

# Exactly 16 baseline Regex rules (4 per category) evaluated in priority order
BASELINE_REGEX_RULES: List[Tuple[str, str, re.Pattern[str]]] = [
    ("R01", "Проблема с оплатой", re.compile(r"\bkaspi\b|\bкаспи\b", re.IGNORECASE)),
    ("R02", "Проблема с оплатой", re.compile(r"списал\w*|возврат\w*", re.IGNORECASE)),
    ("R03", "Проблема с оплатой", re.compile(r"\bчек\b|квитанц\w*", re.IGNORECASE)),
    ("R04", "Проблема с оплатой", re.compile(r"терминал\w*|комисси\w*", re.IGNORECASE)),
    ("R05", "Персонал и очередь", re.compile(r"кассир\w*|продавец|продавц\w*", re.IGNORECASE)),
    ("R06", "Персонал и очередь", re.compile(r"груб\w*|хам\w*|вежлив\w*", re.IGNORECASE)),
    ("R07", "Персонал и очередь", re.compile(r"очеред\w*|стойк\w*\s+выдач\w*", re.IGNORECASE)),
    ("R08", "Персонал и очередь", re.compile(r"сотрудник\w*|персонал\w*", re.IGNORECASE)),
    ("R09", "Ошибка приложения", re.compile(r"завис\w*|не\s+нажима\w*|не\s+работа\w*", re.IGNORECASE)),
    ("R10", "Ошибка приложения", re.compile(r"ошибк\w*|\bбаг\b|crash", re.IGNORECASE)),
    ("R11", "Ошибка приложения", re.compile(r"таймер\w*|сбрасыва\w*|перезагруз\w*", re.IGNORECASE)),
    ("R12", "Ошибка приложения", re.compile(r"\bкод\b|экран\w*", re.IGNORECASE)),
    ("R13", "Качество еды", re.compile(r"бургер\w*|хот-дог\w*|котлет\w*|булочк\w*", re.IGNORECASE)),
    ("R14", "Качество еды", re.compile(r"\bфри\b|крылышк\w*|соус\w*|напит\w*|лимонад\w*", re.IGNORECASE)),
    ("R15", "Качество еды", re.compile(r"холодн\w*|горяч\w*|т[её]пл\w*|сыр\w*", re.IGNORECASE)),
    ("R16", "Качество еды", re.compile(r"вкус\w*|свеж\w*|пережар\w*|порци\w*", re.IGNORECASE)),
]


def predict_baseline_regex(text: str) -> Tuple[str, str]:
    """Return (predicted_label, matched_rule_id) using the 16-rule Regex baseline."""
    for rule_id, label, pattern in BASELINE_REGEX_RULES:
        if pattern.search(text):
            return label, rule_id
    return "Качество еды", "FALLBACK_DEFAULT"


def compute_metrics(y_true: List[str], y_pred: List[str], labels: List[str]) -> Dict[str, object]:
    """Calculate Accuracy, per-class Precision/Recall/F1, macro F1, and confusion matrix."""
    total = len(y_true)
    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    accuracy = correct / total if total else 0.0

    per_class: Dict[str, Dict[str, float | int]] = {}
    f1_scores: List[float] = []
    confusion: Dict[str, Dict[str, int]] = {t: {p: 0 for p in labels} for t in labels}

    for t, p in zip(y_true, y_pred):
        confusion[t][p] += 1

    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in labels if other != label)
        fn = sum(confusion[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        support = sum(confusion[label].values())
        per_class[label] = {
            "support": support,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }
        f1_scores.append(f1)

    macro_f1 = sum(f1_scores) / len(labels) if labels else 0.0
    return {
        "total": total,
        "correct": correct,
        "accuracy": round(accuracy, 4),
        "accuracy_pct": round(accuracy * 100, 2),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "confusion_matrix": confusion,
    }


def main() -> None:
    if len(BASELINE_REGEX_RULES) != 16:
        raise ValueError(f"Expected 16 baseline rules, got {len(BASELINE_REGEX_RULES)}")

    records = []
    with DATASET_PATH.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped:
                records.append(json.loads(stripped))

    y_true: List[str] = []
    y_pred: List[str] = []
    predictions = []

    for rec in records:
        pred_label, matched_rule = predict_baseline_regex(rec["text"])
        y_true.append(rec["expected_label"])
        y_pred.append(pred_label)
        predictions.append(
            {
                "id": rec["id"],
                "text": rec["text"],
                "difficulty": rec.get("difficulty", "standard"),
                "expected_label": rec["expected_label"],
                "predicted_label": pred_label,
                "matched_rule": matched_rule,
                "is_correct": rec["expected_label"] == pred_label,
            }
        )

    metrics = compute_metrics(y_true, y_pred, LABELS)
    label_counts = dict(Counter(y_true))
    hard_total = sum(1 for r in records if r.get("difficulty") == "hard")
    hard_correct = sum(1 for p in predictions if p["difficulty"] == "hard" and p["is_correct"])

    payload = {
        "model": "baseline-regex-16-rules",
        "dataset_path": str(DATASET_PATH.relative_to(ROOT_DIR)).replace("\\", "/"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "rules_count": len(BASELINE_REGEX_RULES),
        "label_distribution": label_counts,
        "hard_examples": {"total": hard_total, "correct": hard_correct},
        "metrics": metrics,
        "predictions": predictions,
    }

    RAW_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with RAW_OUTPUT_PATH.open("w", encoding="utf-8") as out:
        json.dump(payload, out, ensure_ascii=False, indent=2)

    print(f"Dataset: {metrics['total']} examples | Rules: {len(BASELINE_REGEX_RULES)}")
    print(f"Distribution: {label_counts}")
    print(f"Baseline Regex -> Accuracy: {metrics['accuracy_pct']}% ({metrics['correct']}/{metrics['total']}), Macro F1: {metrics['macro_f1']:.4f}")
    for lbl, stats in metrics["per_class"].items():
        print(f"  - {lbl}: P={stats['precision']:.2f}, R={stats['recall']:.2f}, F1={stats['f1']:.2f} (support={stats['support']})")
    print(f"Saved raw results to {RAW_OUTPUT_PATH.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()
