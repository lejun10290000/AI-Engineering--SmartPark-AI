#!/usr/bin/env python3
"""Run the SmartPark Topic 5 private detector mini-evaluation.

Images and independently verified annotations remain in approved local storage.
This runner refuses to score unresolved TODO placeholders in the evaluation JSON.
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
SUPPORTED = ("yolo26n", "rtdetr_r50vd", "yolo11n")


def load_items(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"Evaluation specification not found: {path}")
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list) or len(items) != 10:
        raise ValueError("The private mini-evaluation must contain exactly 10 JSON records.")
    ids: set[str] = set()
    for item in items:
        item_id = str(item.get("id", "")).strip()
        if not item_id or item_id in ids:
            raise ValueError(f"Missing or duplicate evaluation item id: {item_id!r}")
        ids.add(item_id)
        ref = str(item.get("input_reference", ""))
        source = str(item.get("ground_truth_source", ""))
        if "TODO" in ref.upper() or not ref.strip():
            raise ValueError(f"{item_id}: replace input_reference TODO with an approved local image path.")
        if "TODO" in source.upper() or not source.strip():
            raise ValueError(f"{item_id}: record a real independent ground_truth_source before scoring.")
        gt = item.get("ground_truth")
        if not isinstance(gt, dict) or not isinstance(gt.get("boxes_xyxy"), list):
            raise ValueError(f"{item_id}: ground_truth.boxes_xyxy must be a list.")
        for box in gt["boxes_xyxy"]:
            if not isinstance(box, list) or len(box) != 4:
                raise ValueError(f"{item_id}: each ground-truth box must be [x1,y1,x2,y2].")
            if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in box):
                raise ValueError(f"{item_id}: ground-truth box coordinates must be finite numbers.")
            if box[2] <= box[0] or box[3] <= box[1]:
                raise ValueError(f"{item_id}: invalid ground-truth box dimensions: {box}")
    return items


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
        self.class_names: Any = None
        self.checkpoint_revision = "N.V."
        self.checkpoint_sha256 = "N.V."

    def load(self) -> None:
        if self.candidate in ("yolo26n", "yolo11n"):
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise RuntimeError("Install Ultralytics first: pip install ultralytics") from exc
            checkpoint = "yolo26n.pt" if self.candidate == "yolo26n" else "yolo11n.pt"
            self.model = YOLO(checkpoint)
            self.class_names = self.model.names
            weight_path = Path(str(getattr(self.model, "ckpt_path", "")))
            if weight_path.is_file():
                digest = hashlib.sha256()
                with weight_path.open("rb") as weight_file:
                    for chunk in iter(lambda: weight_file.read(1024 * 1024), b""):
                        digest.update(chunk)
                self.checkpoint_sha256 = digest.hexdigest()
            self.checkpoint_revision = checkpoint
        elif self.candidate == "rtdetr_r50vd":
            try:
                import torch
                from transformers import pipeline
            except ImportError as exc:
                raise RuntimeError("Install Transformers and PyTorch: pip install transformers torch pillow") from exc
            dev = 0 if self.device.startswith("cuda") else -1
            if self.device.startswith("cuda:"):
                dev = int(self.device.split(":", 1)[1])
            self.model = pipeline(
                task="object-detection",
                model="PekingU/rtdetr_r50vd",
                device=dev,
            )
            self.checkpoint_revision = str(getattr(self.model.model.config, "_commit_hash", "N.V."))
        else:
            raise ValueError(f"Unsupported candidate: {self.candidate}")

    def predict(self, image: Any) -> list[list[float]]:
        if self.candidate in ("yolo26n", "yolo11n"):
            results = self.model.predict(
                source=image,
                imgsz=self.image_size,
                conf=self.confidence,
                device=self.device,
                verbose=False,
            )
            detections: list[list[float]] = []
            for result in results:
                names = result.names
                boxes = result.boxes
                if boxes is None:
                    continue
                xyxy = boxes.xyxy.detach().cpu().tolist()
                cls_ids = boxes.cls.detach().cpu().tolist()
                for box, cls_id in zip(xyxy, cls_ids):
                    label = str(names[int(cls_id)]).strip().lower()
                    if label == "car":
                        detections.append([float(v) for v in box])
            return detections

        outputs = self.model(image)
        detections = []
        for output in outputs:
            label = str(output.get("label", "")).strip().lower()
            if label != "car":
                continue
            box = output.get("box", {})
            detections.append([
                float(box["xmin"]), float(box["ymin"]),
                float(box["xmax"]), float(box["ymax"]),
            ])
        return detections


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", choices=SUPPORTED, required=True)
    parser.add_argument("--eval-json", type=Path, default=EVAL_DEFAULT)
    parser.add_argument("--data-root", type=Path, default=Path("."),
                        help="Base directory for private input_reference paths.")
    parser.add_argument("--results-csv", type=Path, default=RESULTS_DEFAULT)
    parser.add_argument("--summary-json", type=Path, default=SUMMARY_DEFAULT)
    parser.add_argument("--device", default="cpu", help="cpu, cuda, or cuda:0 (default: cpu)")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.50)
    args = parser.parse_args()

    try:
        items = load_items(args.eval_json)
    except Exception as exc:
        print(f"Evaluation specification is not ready: {exc}", file=sys.stderr)
        return 2

    try:
        from PIL import Image
    except ImportError:
        print("Install Pillow first: pip install pillow", file=sys.stderr)
        return 2

    detector = Detector(args.candidate, args.device, args.imgsz, args.confidence)
    try:
        detector.load()
    except Exception as exc:
        print(f"Could not load {args.candidate}: {exc}", file=sys.stderr)
        return 2

    rows = []
    totals = {"tp": 0, "fp": 0, "fn": 0}
    attempted = completed = errors = 0
    latencies = []

    for item in items:
        item_id = str(item["id"])
        attempted += 1
        image_path = (args.data_root / str(item["input_reference"])).resolve()
        try:
            if not image_path.is_file():
                raise FileNotFoundError(f"Image not found: {image_path}")
            with Image.open(image_path) as opened:
                image = opened.convert("RGB")
            truth = item["ground_truth"]["boxes_xyxy"]
            # Inference timing excludes model loading and disk image reading.
            try:
                import torch
                is_cuda = args.device.startswith("cuda") and torch.cuda.is_available()
                if is_cuda:
                    torch.cuda.synchronize()
            except ImportError:
                is_cuda = False
            start = time.perf_counter()
            predictions = detector.predict(image)
            if is_cuda:
                torch.cuda.synchronize()
            latency_ms = (time.perf_counter() - start) * 1000.0
            tp, fp, fn = match_boxes(predictions, truth, args.iou)
            totals["tp"] += tp
            totals["fp"] += fp
            totals["fn"] += fn
            completed += 1
            latencies.append(latency_ms)
            rows.append({
                "candidate": args.candidate, "item_id": item_id, "status": "OK",
                "tp": tp, "fp": fp, "fn": fn,
                "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
                "f1": ratio(2 * tp, 2 * tp + fp + fn),
                "latency_ms": round(latency_ms, 3), "device": args.device,
                "checkpoint_revision": f"{detector.checkpoint_revision}; sha256={detector.checkpoint_sha256}",
                "notes": f"predictions={len(predictions)}; ground_truth={len(truth)}",
            })
            print(f"{item_id}: TP={tp} FP={fp} FN={fn} latency={latency_ms:.1f} ms")
        except Exception as exc:
            errors += 1
            rows.append({
                "candidate": args.candidate, "item_id": item_id, "status": "ERROR",
                "tp": "", "fp": "", "fn": "", "precision": "", "recall": "", "f1": "",
                "latency_ms": "", "device": args.device,
                "checkpoint_revision": "", "notes": f"{type(exc).__name__}: {exc}",
            })
            print(f"{item_id}: ERROR — {exc}", file=sys.stderr)

    args.results_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "candidate", "item_id", "status", "tp", "fp", "fn", "precision",
        "recall", "f1", "latency_ms", "device", "checkpoint_revision", "notes",
    ]
    existing = []
    if args.results_csv.exists():
        with args.results_csv.open("r", newline="", encoding="utf-8") as stream:
            existing = list(csv.DictReader(stream))
    # Replace rows for this candidate so reruns are not double-counted.
    existing = [row for row in existing if row.get("candidate") != args.candidate]
    with args.results_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing + rows)

    p = ratio(totals["tp"], totals["tp"] + totals["fp"])
    r = ratio(totals["tp"], totals["tp"] + totals["fn"])
    f1 = ratio(2 * totals["tp"], 2 * totals["tp"] + totals["fp"] + totals["fn"])
    summary = {
        "candidate": args.candidate,
        "checkpoint_revision": detector.checkpoint_revision,
        "checkpoint_sha256": detector.checkpoint_sha256,
        "planned": len(items), "attempted": attempted, "completed": completed,
        "errors": errors, "tp": totals["tp"], "fp": totals["fp"], "fn": totals["fn"],
        "precision": p, "recall": r, "f1": f1,
        "median_latency_ms": sorted(latencies)[len(latencies) // 2] if latencies else None,
        "iou_threshold": args.iou, "image_size": args.imgsz,
        "confidence_threshold": args.confidence, "device": args.device,
        "timing_boundary": "PIL image already loaded; model preprocessing/inference/postprocessing through returned boxes; model load and disk IO excluded",
        "warning": "Ten-item detector screening only; not proof of occupancy macro-F1, tracking, p95 latency, or full-system acceptance.",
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
    print(json.dumps(summary, indent=2))
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
