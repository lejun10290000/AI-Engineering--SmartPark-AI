# Week 5 RT-DETR evaluation

**Completed on 29 December 2026.** The [T4 run](../evaluation/week5_rtdetr_summary.json) scored 10/10 cases with no execution errors. The [case results](../evaluation/week5_rtdetr_results.csv) retain timing and fingerprints only alongside scores and run metadata.

## Interpretation

After a synthetic warm-up, the pinned model processed each crop once with confidence 0.25. No car boxes remained after filtering. The detector missed 36 ordinary and 15 dense-scene references. Recall and pooled F1 are zero. Precision is undefined. The two empty controls alone cannot demonstrate selectivity. The download retains only the filtered boxes, so it cannot distinguish low scores from other predicted classes. Inspect those possibilities on separate development data before changing the threshold.

Median pipeline latency was 67.76 ms on a Tesla T4 with CUDA synchronisation. Timing excludes model loading, cropping, decoding and class filtering. GPU and CPU timings describe different hardware. No cost or target-device speed conclusion follows.

See the [reproduction guide](../notebooks/week5_model_selection.md) for the pinned checkpoint and scoring procedure.

## Historical access log


**Date:** 20 December 2026  
**Candidate:** `PekingU/rtdetr_r50vd`  
**Initial status** — blocked locally

## Attempt

```bash
python -m pip index versions transformers -vvv --retries 0 --timeout 5
```

## Observed blocker

The request to `https://pypi.org/simple/transformers/` failed with `Temporary failure in name resolution`. Transformers was not installed and no RT-DETR checkpoint was downloaded. That attempt produced no measurements.

On 28 December, local package and checkpoint access failed with socket error 10013. The next day Colab successfully loaded the model.
