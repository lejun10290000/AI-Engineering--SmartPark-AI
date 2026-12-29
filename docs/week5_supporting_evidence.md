# Week 5 — Supporting evidence and run configuration

## Dataset and split
- Private manifest SHA-256: `11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612`.
- Topic 3 lineage: `data/week3_manifest.json`; compact Week 5 lineage: `evaluation/week5_source_lineage.json`.
- Training: 17 D03/D04 original board-crop images; 201 positive and 1,801 negative HOG windows.
- Evaluation: ten crops from five D01/D05 source frames; six ordinary, two dense and two negative-control crops; 51 positive reference boxes.
- Ground truth: model-assisted and visually reviewed pilot labels, not wholly independent manual annotations.

## Candidate settings
**HOG-SVM:** OpenCV HOG 48x96 window, 16x16 block, 8x8 block stride, 8x8 cell, 9 bins; grayscale histogram equalisation; `LinearSVC(C=0.005, class_weight="balanced", random_state=3563, max_iter=10000, dual="auto")`.

**HOG-Random Forest:** same HOG feature rows and windows; `RandomForestClassifier(n_estimators=60, max_depth=12, min_samples_leaf=2, max_features=0.08, class_weight="balanced", random_state=3563, n_jobs=3)`; windows 40x88, 48x96, 56x112 at 16-pixel stride; score threshold 0.65; NMS IoU 0.25.

## Results
| Candidate | TP | FP | FN | Precision | Recall | F1 | Median crop latency | Training |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HOG-SVM | 25 | 26 | 26 | 0.490 | 0.490 | 0.490 | 86.95 ms | 0.383 s |
| HOG-RF | 21 | 0 | 30 | 1.000 | 0.412 | 0.583 | 671.93 ms | 1.198 s |

Both completed 10/10 with zero execution errors. SVM is faster and has higher recall; RF has higher precision/F1 but misses more cars. Both produced no false positives on the two no-car controls; per-item precision/recall are N/A for empty items with no predictions.

## Runtime and TCO
Python 3.13.5, OpenCV 4.13.0, scikit-learn 1.8.0, NumPy 2.3.5; virtualised AMD EPYC 9V74 CPU, 5 logical CPUs, approximately 5.81 GB available memory. Timing excludes training, ZIP I/O, image decoding and output writing; it is not target-laptop latency. No hosted API fee was incurred. Electricity, compute invoice, labour and depreciation are N.V.; zero API fee is not zero TCO.

## Outstanding system validation
NFR1 full-frame p95 over ≥100 frames; NFR2/RAI1 independent bay labels, macro-F1 and zero false-vacant checks; NFR3/RAI2 annotated tracking and safe guidance; NFR4 at least 19/20 successful sequences; RAI3 100-file retention/privacy review.

## Verification replay, 28 December 2026

The [replay record](../evaluation/week5_verification.json) identifies the verification libraries and fresh timings. All 20 per-crop TP, FP and FN triples matched the original run. The [public CSV](../evaluation/week5_evaluation_results.csv) keeps the original F1 and latency and adds separate SHA-256 fingerprints of the new predictions. The initial experiment did not retain raw boxes. Matching counts cannot establish that original and replayed coordinates were identical.

## Scoring clarification and replay

The [executed Week 5 notebook](../notebooks/week5_model_selection.ipynb) checks all 20 score and prediction references. Per-item F1 is 2TP / (2TP + FP + FN). The two RF misses E03 and E05 score 0.0. Empty predictions on empty references (E09 and E10 for both models) remain undefined. Pooled totals and original timings are unchanged. E09 is too short for the 48 × 96 SVM descriptor. Its adapter returns an empty result without invoking OpenCV scanning. Week 6 includes two supplementary full-height checks.

## Third candidate on 29 December 2026

[RT-DETR](week5_access_attempt.md) completed the same ten cases on a Colab Tesla T4. Zero retained proposals meant zero recall, undefined precision and F1 of zero. HOG-SVM remains the provisional recall leader. The CPU results above are unchanged.
