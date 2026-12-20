# Week 5 local evaluation runner — SmartPark AI

This directory contains the reproducibility plan. The 10-item test cannot run until you populate `evaluation/week5_private_eval.json` with real authorised image references and independently annotated boxes. Do not use the existing replay telemetry as ground truth.

## Environment

Use the same machine and environment for each model. Record:

- OS, CPU, GPU and available memory;
- Python, PyTorch, Ultralytics and Transformers versions;
- exact checkpoint revision and SHA-256;
- image size, confidence threshold, precision/device and preprocessing;
- timing boundary (model load excluded; image read/preprocessing/inference/post-processing declared consistently).

## Candidate A and C (Ultralytics)

```bash
pip install ultralytics
```

```python
from ultralytics import YOLO
model = YOLO("yolo26n.pt")  # candidate A; repeat with yolo11n.pt for C
results = model.predict(source=image_path, imgsz=640, conf=0.25, verbose=False)
```

Map model class IDs to the intended vehicle class from the model's own names. Do not assume that a class index is identical across models. Keep only the target vehicle class and export each predicted box in xyxy pixel coordinates with confidence.

## Candidate B (Transformers RT-DETR)

```bash
pip install transformers torch pillow
```

```python
from transformers import pipeline
detector = pipeline("object-detection", model="PekingU/rtdetr_r50vd", device=0)
outputs = detector(image)
```

Use the same image references. Confirm the label mapping and confidence threshold; log the model's actual label strings and output coordinate format before scoring.

## Matching and metrics

For each image and candidate:
1. Filter to the same intended class (car/vehicle mapping documented for each checkpoint).
2. Match predicted boxes to manual ground-truth boxes one-to-one at IoU >= 0.50 (greedy highest-IoU matching is acceptable if applied identically).
3. Count TP, FP and FN; calculate precision, recall and F1. Empty images must still count all predictions as false positives.
4. Record per-image latency with model loading excluded and a consistent timing boundary.
5. Record ERROR results; never silently drop failed items.

The `evaluation/week5_evaluation_results.csv` file is an empty results template. Populate it only from actual runs. Do not claim that detector F1 is the same as parking-bay occupancy macro-F1. The formal Topic 2 NFR1 latency test still requires at least 100 frames, and NFR2/NFR3/RAI1/RAI2/RAI3 require their own labelled scenarios and checks.
