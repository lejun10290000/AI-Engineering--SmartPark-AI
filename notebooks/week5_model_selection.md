# Week 5 — Reproduction guide

## Tested local candidates

Run from the repository root with the private ZIP in approved storage:

```bash
pip install opencv-python-headless scikit-learn numpy
python scripts/week5_model_selection.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --lineage-json evaluation/week5_source_lineage.json
```

The runner verifies the private manifest fingerprint and SHA-256 hashes for 17 D03/D04 training images and five D01/D05 evaluation source images. HOG-SVM and HOG-Random Forest share the same 2,002 HOG training windows (201 positive, 1,801 negative). The RF probability threshold is fixed at 0.65; do not tune it using the ten evaluation crops.

The test labels are model-assisted and visually reviewed. Results are a small model-selection screen, not independent accuracy evidence.

## Optional pretrained candidate

RT-DETR model card: https://huggingface.co/PekingU/rtdetr_r50vd (Apache-2.0). In an internet-enabled approved runtime, install and run:

```bash
pip install transformers accelerate torch pillow
python scripts/week5_run_rtdetr.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --lineage-json evaluation/week5_source_lineage.json
```

It remains Not Tested in the recorded run due to DNS failure reaching pypi.org. See `docs/week5_access_attempt.md`.

## Interpretation

Detection F1 is not bay occupancy macro-F1. Full-system latency, occupancy, false-vacant, tracking, guidance, reliability and privacy-retention tests remain outstanding.
