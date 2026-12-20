#!/usr/bin/env python3
"""Controlled local detector comparison for SmartPark AI Topic 5.

The archive's manifest.json is the ground-truth source for the selected ten
items. Its labels are model-assisted and visually reviewed, so this is a
small model-selection screen, not an independent benchmark.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

EVAL_DEFAULT = Path("evaluation/week5_private_eval.json")
RESULTS_DEFAULT = Path("evaluation/week5_evaluation_results.csv")
SUMMARY_DEFAULT = Path("evaluation/week5_evaluation_summary.json")
SUPPORTED = ("detr_r50", "rtdetr_r50vd", "yolo26n")
MODEL_IDS = {
    "detr_r50": "facebook/detr-resnet-50",
    "rtdetr_r50vd": "PekingU/rtdetr_r50vd",
    "yolo26n": "yolo26n.pt",
}


def load_items(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"Evaluation specification not found: {path}")
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list) or len(items) != 10:
        raise ValueError("The private mini-evaluation must contain exactly 10 records.")
    seen: set[str] = set()
    for item in items:
        item_id = str(item.get("id", "")).strip()
        if not item_id or item_id in seen:
            raise ValueError(f"Missing or duplicate item id: {item_id!r}")
        seen.add(item_id)
        for key in ("input_reference", "source_record_id", "ground_truth_annotation_reference"):
            if not str(item.get(key, "")).strip() or "TODO" in str(item.get(key, "")).upper():
                raise ValueError(f"{item_id}: {key} is missing or unresolved.")
    return items


def resolve_ground_truth(items: list[dict[str, Any]], data_root: Path, manifest_path: Path) -> None:
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Private source manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = manifest.get("records")
    if not isinstance(records, list):
        raise ValueError("manifest.json does not contain a records list.")
    by_id = {str(record.get("record_id")): record for record in records}
    from PIL import Image

    for item in items:
        item_id = item["id"]
        record_id = item["source_record_id"]
        record = by_id.get(record_id)
        if record is None:
            raise ValueError(f"{item_id}: source record {record_id!r} is absent from manifest.json.")
        if record.get("image_path") != item["input_reference"]:
            raise ValueError(f"{item_id}: image path does not match its manifest record.")
        image_path = (data_root / item["input_reference"]).resolve()
        if not image_path.is_file():
            raise FileNotFoundError(f"{item_id}: image file not found: {image_path}")
        with Image.open(image_path) as image:
            width, height = image.size
            image.load()
        boxes = record.get("boxes", [])
        converted: list[list[float]] = []
        for row in boxes:
            if not isinstance(row, list) or len(row) != 5:
                raise ValueError(f"{item_id}: invalid YOLO-style manifest box: {row!r}")
            class_id, xc, yc, bw, bh = row
            if int(class_id) != 0:
                continue
            x1 = max(0.0, (float(xc) - float(bw) / 2.0) * width)
            y1 = max(0.0, (float(yc) - float(bh) / 2.0) * height)
            x2 = min(float(width), (float(xc) + float(bw) / 2.0) * width)
            y2 = min(float(height), (float(yc) + float(bh) / 2.0) * height)
            if x2 <= x1 or y2 <= y1:
                raise ValueError(f"{item_id}: invalid converted box.")
            converted.append([x1, y1, x2, y2])
        expected_count = int(record.get("box_count", len(boxes)))
        if expected_count != len(boxes):
            raise ValueError(f"{item_id}: manifest box_count does not match annotation rows.")
        item["_ground_truth_boxes"] = converted
        item["_image_size"] = [width, height]
        item["_annotation_origin"] = record.get("annotation_origin", "not recorded")


def iou(a: list[float], b: list[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def match_boxes(pred: list[list[float]], truth: list[list[float]], threshold: float) -> tuple[int, int, int]:
    pairs = []
    for pi, p in enumerate(pred):
        for gi, g in enumerate(truth):
            score = iou(p, g)
            if score >= threshold:
                pairs.append((score, pi, gi))
    pairs.sort(reverse=True)
    used_p: set[int] = set()
    used_g: set[int] = set()
    for _, pi, gi in pairs:
        if pi not in used_p and gi not in used_g:
            used_p.add(pi)
            used_g.add(gi)
    tp = len(used_p)
    return tp, len(pred) - tp, len(truth) - tp


def ratio(n: int, d: int) -> float | None:
    return n / d if d else None


class Detector:
    def __init__(self, candidate: str, device: str, image_size: int, confidence: float):
        self.candidate = candidate
        self.device = device
        self.image_size = image_size
        self.confidence = confidence
        self.model: Any = None
        self.model_id = MODEL_IDS[candidate]
        self.checkpoint_revision = "N.V."
        self.checkpoint_sha256 = "N.V."

    def load(self) -> None:
        if self.candidate in ("detr_r50", "rtdetr_r50vd"):
            try:
                import torch
                from transformers import pipeline
            except ImportError as exc:
                raise RuntimeError("Install dependencies: pip install transformers accelerate torch pillow") from exc
            if self.device.startswith("cuda"):
                if not torch.cuda.is_available():
                    raise RuntimeError("CUDA was requested but is not available in this runtime.")
                device_index = int(self.device.split(":", 1)[1]) if ":" in self.device else 0
            else:
                device_index = -1
            self.model = pipeline(
                task="object-detection",
                model=self.model_id,
                device=device_index,
            )
            self.checkpoint_revision = str(getattr(self.model.model.config, "_commit_hash", "N.V."))
        elif self.candidate == "yolo26n":
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise RuntimeError("Install Ultralytics first: pip install ultralytics") from exc
            self.model = YOLO(self.model_id)
            model_path = Path(str(getattr(self.model, "ckpt_path", "")))
            if model_path.is_file():
                digest = hashlib.sha256()
                with model_path.open("rb") as model_file:
                    for chunk in iter(lambda: model_file.read(1024 * 1024), b""):
                        digest.update(chunk)
                self.checkpoint_sha256 = digest.hexdigest()
            self.checkpoint_revision = self.model_id
        else:
            raise ValueError(f"Unsupported candidate: {self.candidate}")

    def predict(self, image: Any) -> list[dict[str, Any]]:
        if self.candidate in ("detr_r50", "rtdetr_r50vd"):
            outputs = self.model(image, threshold=self.confidence)
            detections = []
            for output in outputs:
                if str(output.get("label", "")).strip().lower() != "car":
                    continue
                box = output.get("box", {})
                detections.append({
                    "box_xyxy": [
                        float(box["xmin"]), float(box["ymin"]),
                        float(box["xmax"]), float(box["ymax"]),
                    ],
                    "score": float(output.get("score", 0.0)),
                    "label": str(output.get("label", "car")),
                })
            return detections

        results = self.model.predict(
            source=image,
            imgsz=self.image_size,
            conf=self.confidence,
            device=self.device,
            verbose=False,
        )
        detections = []
        for result in results:
            if result.boxes is None:
                continue
            xyxy = result.boxes.xyxy.detach().cpu().tolist()
            cls_ids = result.boxes.cls.detach().cpu().tolist()
            scores = result.boxes.conf.detach().cpu().tolist()
            for box, cls_id, score in zip(xyxy, cls_ids, scores):
                label = str(result.names[int(cls_id)]).strip().lower()
                if label == "car":
                    detections.append({
                        "box_xyxy": [float(v) for v in box],
                        "score": float(score),
                        "label": label,
                    })
        return detections


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", choices=SUPPORTED, required=True)
    parser.add_argument("--eval-json", type=Path, default=EVAL_DEFAULT)
    parser.add_argument("--data-root", type=Path, default=Path("."),
                        help="Root directory created by extracting smartpark_fyp_review_input.zip.")
    parser.add_argument("--manifest-file", type=Path, default=Path("manifest.json"),
                        help="Private archive manifest.json, absolute or relative to data-root.")
    parser.add_argument("--results-csv", type=Path, default=RESULTS_DEFAULT)
    parser.add_argument("--summary-json", type=Path, default=SUMMARY_DEFAULT)
    parser.add_argument("--predictions-json", type=Path, default=None)
    parser.add_argument("--device", default="cpu", help="cpu, cuda, or cuda:0 (default: cpu)")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.50)
    parser.add_argument("--validate-only", action="store_true",
                        help="Validate all ten paths and resolve ground truth without loading a model.")
    args = parser.parse_args()

    try:
        items = load_items(args.eval_json)
        manifest_path = args.manifest_file if args.manifest_file.is_absolute() else args.data_root / args.manifest_file
        resolve_ground_truth(items, args.data_root, manifest_path)
    except Exception as exc:
        print(f"Evaluation data validation failed: {exc}", file=sys.stderr)
        return 2

    print("Validated ten private evaluation items:")
    for item in items:
        print(f"  {item['id']} {item['source_record_id']}: {len(item['_ground_truth_boxes'])} GT boxes; {item['_image_size']}")
    if args.validate_only:
        return 0

    try:
        from PIL import Image
        import torch
    except ImportError as exc:
        print(f"Missing runtime dependency: {exc}", file=sys.stderr)
        return 2

    detector = Detector(args.candidate, args.device, args.imgsz, args.confidence)
    try:
        detector.load()
    except Exception as exc:
        print(f"Could not load {args.candidate}: {exc}", file=sys.stderr)
        return 2

    rows: list[dict[str, Any]] = []
    predictions_record: list[dict[str, Any]] = []
    totals = {"tp": 0, "fp": 0, "fn": 0}
    attempted = completed = errors = 0
    latencies: list[float] = []

    for item in items:
        item_id = str(item["id"])
        attempted += 1
        image_path = (args.data_root / str(item["input_reference"])).resolve()
        try:
            with Image.open(image_path) as opened:
                image = opened.convert("RGB")
                image.load()
            truth = item["_ground_truth_boxes"]
            if args.device.startswith("cuda") and torch.cuda.is_available():
                torch.cuda.synchronize()
            start = time.perf_counter()
            predictions = detector.predict(image)
            if args.device.startswith("cuda") and torch.cuda.is_available():
                torch.cuda.synchronize()
            latency_ms = (time.perf_counter() - start) * 1000.0
            pred_boxes = [p["box_xyxy"] for p in predictions]
            tp, fp, fn = match_boxes(pred_boxes, truth, args.iou)
            totals["tp"] += tp
            totals["fp"] += fp
            totals["fn"] += fn
            completed += 1
            latencies.append(latency_ms)
            rows.append({
                "candidate": args.candidate, "model_id": detector.model_id,
                "item_id": item_id, "status": "OK",
                "tp": tp, "fp": fp, "fn": fn,
                "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
                "f1": ratio(2 * tp, 2 * tp + fp + fn),
                "latency_ms": round(latency_ms, 3), "device": args.device,
                "checkpoint_revision": detector.checkpoint_revision,
                "notes": f"predictions={len(pred_boxes)}; ground_truth={len(truth)}",
            })
            predictions_record.append({
                "item_id": item_id, "input_reference": item["input_reference"],
                "predictions": predictions,
                "tp": tp, "fp": fp, "fn": fn, "latency_ms": round(latency_ms, 3),
            })
            print(f"{item_id}: TP={tp} FP={fp} FN={fn} latency={latency_ms:.1f} ms")
        except Exception as exc:
            errors += 1
            rows.append({
                "candidate": args.candidate, "model_id": detector.model_id,
                "item_id": item_id, "status": "ERROR",
                "tp": "", "fp": "", "fn": "", "precision": "", "recall": "", "f1": "",
                "latency_ms": "", "device": args.device,
                "checkpoint_revision": detector.checkpoint_revision,
                "notes": f"{type(exc).__name__}: {exc}",
            })
            predictions_record.append({
                "item_id": item_id, "input_reference": item["input_reference"],
                "status": "ERROR", "error": f"{type(exc).__name__}: {exc}",
            })
            print(f"{item_id}: ERROR — {exc}", file=sys.stderr)

    args.results_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "candidate", "model_id", "item_id", "status", "tp", "fp", "fn",
        "precision", "recall", "f1", "latency_ms", "device", "checkpoint_revision", "notes",
    ]
    existing = []
    if args.results_csv.exists():
        with args.results_csv.open("r", newline="", encoding="utf-8") as stream:
            existing = list(csv.DictReader(stream))
    existing = [row for row in existing if row.get("candidate") != args.candidate]
    with args.results_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing + rows)

    precision = ratio(totals["tp"], totals["tp"] + totals["fp"])
    recall = ratio(totals["tp"], totals["tp"] + totals["fn"])
    f1 = ratio(2 * totals["tp"], 2 * totals["tp"] + totals["fp"] + totals["fn"])
    sorted_latencies = sorted(latencies)
    summary = {
        "candidate": args.candidate, "model_id": detector.model_id,
        "checkpoint_revision": detector.checkpoint_revision,
        "checkpoint_sha256": detector.checkpoint_sha256,
        "planned": len(items), "attempted": attempted, "completed": completed,
        "errors": errors, "tp": totals["tp"], "fp": totals["fp"], "fn": totals["fn"],
        "precision": precision, "recall": recall, "f1": f1,
        "median_latency_ms": sorted_latencies[len(sorted_latencies) // 2] if sorted_latencies else None,
        "iou_threshold": args.iou, "image_size": args.imgsz,
        "confidence_threshold": args.confidence, "device": args.device,
        "timing_boundary": "PIL image read/decode excluded; model preprocessing, inference and postprocessing included; model load excluded.",
        "ground_truth_note": "FYP manifest model-assisted visually reviewed labels; do not describe as independent hand-labelled benchmark.",
        "warning": "Ten-item detector screening only; not parking-bay macro-F1, tracking association, p95 latency, or full-system acceptance.",
    }
    args.summary_json.parent.mkdir(parents=True, exist_ok=True)
    summaries = []
    if args.summary_json.exists():
        try:
            summaries = json.loads(args.summary_json.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            summaries = []
    summaries = [s for s in summaries if s.get("candidate") != args.candidate]
    summaries.append(summary)
    args.summary_json.write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8")

    pred_path = args.predictions_json or args.results_csv.with_name(f"week5_predictions_{args.candidate}.json")
    pred_path.parent.mkdir(parents=True, exist_ok=True)
    pred_path.write_text(json.dumps({
        "candidate": args.candidate, "model_id": detector.model_id,
        "checkpoint_revision": detector.checkpoint_revision,
        "items": predictions_record,
    }, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Predictions written to: {pred_path}")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
