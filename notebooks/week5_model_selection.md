# Week 5 — Reproduction guide

## Tested local candidates

Run from the repository root with the approved archive outside Git. The CPU runner defaults to runs/week5/. The Week 5 runners reject output paths in the published evaluation folder. The [executed notebook](week5_model_selection.ipynb) also compares all 20 fingerprints.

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

## Reproduce the 29 December RT-DETR screen

The [recorded T4 environment](../evaluation/week5_rtdetr_summary.json) used Python 3.13.18, PyTorch 2.14.1+cu130 and Transformers 5.24.1. The [Colab cell](../scripts/colab_t4.py) pins PekingU/rtdetr_r50vd to df939e661d8c52e80608d1ec566561aabd25a4e7.

1. Set SMARTPARK_FYP_INPUT_ZIP locally. From the repository root run the first command below. It creates a new private archive with five verified JPEGs and the crop definitions. Keep it outside Git.
2. Open the [dedicated notebook](week5_rtdetr_t4.ipynb) in an approved Colab T4 session and run section B in order. Section A contains the saved local verification of the original download and a latency chart. Select only that smaller ZIP. Save the private download outside Git.
3. Run the second command locally with the downloaded file path. Compare the resulting CSV and summary with the recorded evidence. Times can vary.

~~~bash
python -m scripts.prepare_t4_input ../smartpark_t4_inputs.zip
python -m scripts.score_t4 ../smartpark_t4_private.json runs/week5
~~~

The full-archive local adapter in scripts/week5_run_rtdetr.py is a separate option. No GPU is required to inspect the recorded scores.

## Interpretation

Detection F1 is not bay occupancy macro-F1. Full-system latency, occupancy, false-vacant, tracking, guidance, reliability and privacy-retention tests remain outstanding.

## Checking a replay

The runner verifies the exact public case file and the private manifest before resolving boxes. It scores each crop in memory. The public row contains F1 (blank when undefined), status, latency, runtime identity and an output fingerprint. It omits individual reference counts and raw predictions. For each candidate and item, the runner serialises the candidate ID, item ID and lexicographically sorted crop-local boxes as a compact JSON array, then computes SHA-256 over its UTF-8 bytes.

Compare the replay's prediction_sha256 with the matching candidate and item in the published CSV. Timings come from the selection run. RF misses E03 and E05 now explicitly score zero. Only empty pairs have undefined F1. The publication adds two provenance fields to distinguish them from the verification fingerprints. A different library build may change coordinates even with equal F1. Check [the verification environment](../evaluation/week5_verification.json) before interpreting a mismatch.
