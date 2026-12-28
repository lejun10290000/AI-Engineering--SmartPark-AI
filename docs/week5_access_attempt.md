# Week 5 — RT-DETR access attempt evidence

**Date:** 20 December 2026  
**Candidate:** `PekingU/rtdetr_r50vd`  
**Status:** **Not Tested**

## Attempt

```bash
python -m pip index versions transformers -vvv --retries 0 --timeout 5
```

## Observed blocker

The request to `https://pypi.org/simple/transformers/` failed with `Temporary failure in name resolution`. Transformers was not installed and no RT-DETR checkpoint was downloaded. No RT-DETR score or latency is reported.

## Recovery

Run `scripts/week5_run_rtdetr.py` in an internet-enabled local environment or approved Colab runtime on the same ten-item specification and source-lineage file. Record checkpoint revision, device, threshold, per-item outputs, failures, quality and latency before changing the candidate status.

## Documentary evidence

The [official PekingU/rtdetr_r50vd model card](https://huggingface.co/PekingU/rtdetr_r50vd) documents RT-DETR object detection and Apache-2.0. Documentary eligibility is not a completed execution.

## Follow-up on 28 December 2026

The local environment blocked package access and the model configuration request to https://huggingface.co/PekingU/rtdetr_r50vd/resolve/main/config.json with Windows socket error 10013. The required runtime and checkpoint were unavailable. Zero cases were attempted. No private image was transferred. The [Week 5 notebook](../notebooks/week5_model_selection.ipynb) includes an opt-in run for an approved environment.
