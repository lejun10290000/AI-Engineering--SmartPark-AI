# Week 5 - Reproducible Model Selection Runs

## Current controlled comparison
The ten-item specification is in `evaluation/week5_private_eval.json`. The private image archive is not committed. The compact `evaluation/week5_source_lineage.json` traces the selected source images and training images to the audited Topic 3 manifest and stores their SHA-256 hashes. The runner verifies the private manifest fingerprint and relevant image hashes before training or scoring.

Two trained local classifiers use the same HOG features and same 2,002 training windows:
- HOG + Linear SVM: 201 positive car windows, 1,801 negative windows.
- HOG + Random Forest: same features and windows; 60 trees, depth 12, minimum leaf 2, max_features 0.08, fixed seed 3563.

The ground-truth boxes are model-assisted and visually reviewed pilot annotations. The ten crops come from five frames across D01/D05; this is a small selection comparison, not an independent benchmark.

## Reproduce Candidate A and B
Run from the repository root. Keep the private ZIP in approved local storage:

```bash
pip install opencv-python-headless scikit-learn numpy
python scripts/week5_model_selection.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --lineage-json evaluation/week5_source_lineage.json
```

The script writes:
- `evaluation/week5_evaluation_results.csv` (per-item TP/FP/FN and latency);
- `evaluation/week5_evaluation_summary.json` (aggregate metrics and runtime details).

The fixed HOG-RF probability threshold is 0.65; it was not swept or optimised on the ten evaluation items.

## Candidate C - optional pretrained RT-DETR R50vd
Official model card: https://huggingface.co/PekingU/rtdetr_r50vd (Apache-2.0).

The first run requires internet access to install Transformers and download the checkpoint:

```bash
pip install transformers accelerate torch pillow
python scripts/week5_run_rtdetr.py \
  --input-zip /path/to/smartpark_fyp_review_input.zip \
  --eval-json evaluation/week5_private_eval.json \
  --lineage-json evaluation/week5_source_lineage.json
```

RT-DETR is Not Tested in the recorded run because the package index could not be resolved (DNS failure). See `docs/week5_access_attempt.md`; do not mark it tested until actual inference output exists.

## Interpretation boundary
Object-detection F1 is not parking-bay occupancy macro-F1. This mini evaluation does not establish NFR1 p95 latency over at least 100 full frames, NFR2 bay-state macro-F1, RAI1 false-vacant safety, NFR3 tracking association, RAI2 safe guidance, NFR4 repeated-run reliability or RAI3 privacy retention. System-level acceptance remains HOLD.
