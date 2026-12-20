# Week 5 — Reproducible Model Selection Runs

## Current evidence
The ten-item set is defined in `evaluation/week5_private_eval.json`. The original images and `manifest.json` remain in the private ZIP; do not commit the ZIP or extracted images to GitHub. The local runner reads the source manifest and verifies that every input path matches its source record.

Ground-truth boxes retain the original model-assisted, visually reviewed pilot provenance. Results are a small selection screen, not an independent benchmark.

## Candidate A and B — tested local baselines
Install Python, OpenCV, NumPy and scikit-learn:

```bash
pip install opencv-python-headless scikit-learn numpy
python scripts/week5_model_selection.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --results-csv evaluation/week5_evaluation_results.csv
```

Candidate A trains HOG + Linear SVM using D03/D04 full-board detector images only (201 positive and 1,801 negative windows). Candidate B uses the separate D02 empty-board image as a background reference. Both are run on the same ten crops and scored by one-to-one IoU >= 0.50 matching.

## Candidate C — optional pretrained RT-DETR R50vd
Official model card: https://huggingface.co/PekingU/rtdetr_r50vd (Apache-2.0; Transformers object-detection route).

Run this in an internet-enabled local or approved Colab runtime after installing Transformers, Accelerate, PyTorch and Pillow:

```bash
pip install transformers accelerate torch pillow
python scripts/week5_run_rtdetr.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json
```

RT-DETR was Not Tested in the current run because package-index DNS/network access was unavailable. Do not mark it tested until actual result files are produced.

## Interpretation boundary
Object-detection F1 is not parking-bay occupancy macro-F1. This ten-item screen does not evaluate the separate Topic 2 tests for full-system p95 latency (at least 100 frames), tracking association, bay transitions, false-vacant recommendations, 20-run reliability or privacy retention.
