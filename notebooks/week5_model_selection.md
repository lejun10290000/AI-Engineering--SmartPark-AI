# Week 5 — Reproduction guide

## Tested local candidates

Run from the repository root with the approved archive outside Git. The paths below preserve the historical benchmark. The [executed notebook](week5_model_selection.ipynb) also compares all 20 fingerprints.

```bash
python -m pip install -r requirements-week6.txt
python scripts/week5_model_selection.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --lineage-json evaluation/week5_source_lineage.json \
  --results-csv runs/week5/replay.csv --summary-json runs/week5/replay.json
```

The runner verifies the private manifest fingerprint and SHA-256 hashes for 17 D03/D04 training images and five D01/D05 evaluation source images. HOG-SVM and HOG-Random Forest share the same 2,002 HOG training windows (201 positive, 1,801 negative). The RF probability threshold is fixed at 0.65; do not tune it using the ten evaluation crops.

The test labels are model-assisted and visually reviewed. Results are a small model-selection screen, not independent accuracy evidence.

## Optional pretrained candidate

RT-DETR model card: https://huggingface.co/PekingU/rtdetr_r50vd (Apache-2.0). In an internet-enabled approved runtime, install and run:

```bash
python -m pip install transformers accelerate torch torchvision timm pillow
python scripts/week5_run_rtdetr.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --lineage-json evaluation/week5_source_lineage.json \
  --results-csv runs/week5/rtdetr.csv --summary-json runs/week5/rtdetr.json
```

It remains Not Tested in the recorded run due to DNS failure reaching pypi.org. See `docs/week5_access_attempt.md`.

## Interpretation

Detection F1 is not bay occupancy macro-F1. Full-system latency, occupancy, false-vacant, tracking, guidance, reliability and privacy-retention tests remain outstanding.

## Checking a replay

The runner verifies the exact public case file and the private manifest before resolving boxes. It scores each crop in memory. The public row contains F1 (blank when undefined), status, latency, runtime identity and an output fingerprint. It omits individual reference counts and raw predictions. For each candidate and item, the runner serialises the candidate ID, item ID and lexicographically sorted crop-local boxes as a compact JSON array, then computes SHA-256 over its UTF-8 bytes.

Compare the replay's prediction_sha256 with the matching candidate and item in the published CSV. Timings come from the selection run. RF misses E03 and E05 now explicitly score zero. Only empty pairs have undefined F1. The publication adds two provenance fields to distinguish them from the verification fingerprints. A different library build may change coordinates even with equal F1. Check [the verification environment](../evaluation/week5_verification.json) before interpreting a mismatch.
