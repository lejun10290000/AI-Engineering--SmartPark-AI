# SmartPark AI model selection

Chua Le Jun  |  A24AI0103  |  AI Engineering, Topic 5  |  Version 1.6  |  29 December 2026

> Use HOG with a linear SVM for offline development. It found four more cars than Random Forest and took about one eighth of the time per crop. The full parking system remains on hold.

## 1. Decision context and traceability

SmartPark aims to help drivers find parking and operators monitor a miniature layout. The detector proposes car locations in one camera image. Tracking across frames belongs to FR2. Occupancy, bay updates, availability and guidance require additional components under FR1 and FR3 to FR5.

The [Week 2 architecture](../docs/week2_architecture_decisions.md) separates the camera, privacy checks, vision model, bay layout, temporary state, guidance and evaluation. A missed car could lead to an incorrect vacancy recommendation. RAI1 and RAI2 therefore require independent checks before the system can guide anyone.

| Evidence | What it establishes |
|---|---|
| [Week 3 index](../data/processed/image_manifest.csv) and [manifest](../data/week3_manifest.json) | The batch contains 85 detector images and 200 replay frames. The [Part C index](../data/pipeline_v1/images/image_manifest.csv) reproduces the same 285 references in order. |
| [Week 4 quality report](../docs/week4_data_quality_report.md) | All applicable checks passed. The GO decision covers offline development and replay. Model-assisted boxes and prototype telemetry cannot certify physical accuracy. |
| [Week 5 lineage](../evaluation/week5_source_lineage.json) | The runner checks 17 training images and five evaluation frames against the audited private archive. Only the local scorer receives evaluation labels. |

## 2. Build, buy, adopt or adapt

Build two lightweight detectors with shared histogram of oriented gradients (HOG) features. Use local CPU inference for the prototype. Screen the pretrained model on five approved images in Colab with labels retained locally. Defer fine-tuning until independently labelled sessions show which errors persist. Retrieval and prompting are outside this image detection task.

---

## 3. Candidate evidence

The original experiment ran on 20 December 2026. All candidates target car bounding boxes in original crop pixels. The two custom models fit at runtime and have no separately saved weights. The training split, settings and source checks define their versions.

| Candidate | Implementation and evidence | Status |
|---|---|---|
| A. HOG-SVM v1 (R, L) | SmartPark uses OpenCV HOG and scikit-learn LinearSVC on the local CPU. A sliding window produces proposals. | 10 of 10 scored |
| B. HOG-RF v1 (R, L) | SmartPark uses the same training features and scikit-learn RandomForestClassifier with multi-scale windows. | 10 of 10 scored |
| C. RT-DETR (M) | PekingU/rtdetr_r50vd, revision df939e6. Car filter at 0.25 on a Colab Tesla T4. | 10 of 10 scored |

On 29 December, [Colab inference](../scripts/colab_t4.py) succeeded after two local access failures. [Local scoring](../scripts/score_t4.py) used the same ten crops, matching rules and private labels.

## 4. Seven engineering criteria

R = [runner](../scripts/week5_model_selection.py), T = [test summary](../evaluation/week5_evaluation_summary.json), L = library sources on p. 5, M = [model and access record](../docs/week5_access_attempt.md).

| Criterion | A and B | C |
|---|---|---|
| Data handling (R, M) | Local CPU. Private images remain in approved storage. | Five images in Colab. Labels stayed local. |
| Origin and licence (L, M) | OpenCV, Apache-2.0. Scikit-learn, BSD 3-Clause. Retain notices. | Apache-2.0 on the model card. |
| Quality and speed (T, M) | A had higher recall. B had higher F1 and precision. | F1 0.000 on T4. |
| Functionality (R, M) | Both return car boxes only. | No retained car boxes. |
| Deployment (R, M) | A uses OpenCV scanning. B scores three window sizes. | Needs PyTorch and model files. |
| Cost (T, M) | No hosted fee. Total cost remains unverified. | Runtime cost unknown. |
| Engineering effort (R, M) | Shared training code. B adds a probability cutoff and window loop. | Pin weights and audit class mapping. |

---

## 5. Hard filters and priorities

| Filter | Evidence and decision |
|---|---|
| H1. Local data and RAI3 | A and B passed for approved local processing. C ran in Colab for evaluation only. Local deployment remains unverified. |
| H2. FR2 input and output | A and B returned usable boxes. C returned no car proposals at 0.25. Track identity remains untested for all three. |
| H3. Permitted access | The documented library and model licences permit the proposed routes subject to their terms. Check notices before redistribution. |
| H4. NFR2 and RAI1 | Pending independent occupancy labels. The target is macro-F1 of at least 0.90 with zero false vacancies in at least 100 occupied observations. |
| H5. NFR1 | Pending full-system timing. The 95th percentile must be at most two seconds over at least 100 frames on target hardware. |

A and B qualified for the pilot. Rank by S1, higher recall, then S2, lower median detector latency. Later tests must measure the cost of false alarms on tracking and occupancy.

## 6. Private evaluation design

The [ten cases](../evaluation/week5_private_eval.json) cover six ordinary crops, two dense crops and two road controls. They share five D01 and D05 frames. The split separates these sources from the D03 and D04 training images. The 51 reference boxes came from visually reviewed model proposals. The small, correlated sample limits generalisation.

The scorer reads class 0 boxes from the private manifest, converts normalised centre coordinates to pixels and clips each box to the crop. At least 70% of its original area must remain. One-to-one matches require intersection over union of 0.50 or higher. Each match counts as TP, each unmatched prediction as FP and each missed reference as FN. F1 pools these counts across the ten crops.

Both HOG models used 201 positive and 1,801 negative training windows. HOG uses a 48 by 96 window, 16 by 16 blocks, 8 by 8 stride and cells, nine bins and greyscale histogram equalisation. Both use balanced class weights and seed 3563. No threshold sweep was performed on the evaluation items.

---

## Results and failure analysis

The SVM used C = 0.005, dual auto and 10,000 maximum iterations. Its scan used stride 8, scale 1.03, hit threshold 0.15 and grouping 1. The forest used 60 trees, depth 12, minimum leaf size 2 and feature fraction 0.08. It scored 40 by 88, 48 by 96 and 56 by 112 windows at stride 16 with a 0.65 threshold. Both suppressed overlaps at IoU 0.25.

| Measurement | A. HOG-SVM | B. HOG-RF | C. RT-DETR |
|---|---|---|---|
| Planned / attempted / completed / scored | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 |
| Execution errors | 0 | 0 | 0 |
| Matches / false alarms / misses | 25 / 26 / 26 | 21 / 0 / 30 | 0 / 0 / 51 |
| Precision / recall / F1 | 0.490 / 0.490 / 0.490 | 1.000 / 0.412 / 0.583 | N/A / 0 / 0 |
| Median detector time per crop | 86.95 ms | 671.93 ms | 67.76 ms (T4) |
| Training time | 0.383 s | 1.198 s | Pretrained |

### Which scenes caused problems?

| Group | A. TP / FP / FN | B. TP / FP / FN | C. TP / FP / FN |
|---|---|---|---|
| Ordinary, E01 to E06 | 18 / 18 / 18 | 17 / 0 / 19 | 0 / 0 / 36 |
| Dense, E07 and E08 | 7 / 8 / 8 | 4 / 0 / 11 | 0 / 0 / 15 |
| Road controls, E09 and E10 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

B missed 11 of 15 labelled cars in the dense scenes. A found three more but added eight false alarms there. No detector returned a box on the controls. F1 is undefined when both sets are empty. E09 is only 90 pixels tall, shorter than A's 96-pixel window, so it offers limited evidence about false alarms.

The original CPU run used Python 3.13.5, OpenCV 4.13.0, scikit-learn 1.8.0 and NumPy 2.3.5 on a shared AMD EPYC 9V74 CPU with five logical processors. Timing excludes training, ZIP access, decoding and export. No hosted fee was incurred. Electricity, labour, compute invoice and depreciation were not measured.

---

## 7. Selection and trade-offs

> The SVM is a provisional proposal generator. Its 26 misses rule out treating an empty result as permission to recommend a bay.

A detected 25 of 51 cars versus 21 for B and ran about 7.7 times faster by median latency. B remains a useful precision comparator. Preserve unknown states until the system has independent evidence of occupancy and track identity. No detector has passed full-system acceptance.

C missed all 51 cars. Precision is undefined because no car boxes survived filtering. Its warm GPU latency cannot establish a speed advantage on the target CPU. See the [T4 results](../evaluation/week5_rtdetr_summary.json).

## 8. Adaptation decision

Collect new sessions with different lighting, camera positions and occlusions. Split by recording session before training or tuning. Diagnose false positives and misses on separate validation data. Use independent test labels for final acceptance. Keep the original ten crops for development comparisons.

## 9. When to revisit the decision

Reopen the comparison if new development data become available, permissions change, or the application misses H4 or H5. Require at least 90% correct track association across 20 annotated clips, zero guidance from unconfirmed tracks, 19 successful sequences out of 20 and no privacy violations in a 100-file review. Investigate failures before replacing a model.

## 10. Version and evidence register

Chua Le Jun, 29 December 2026. Version 1.6 adds the T4 screen and preserves CPU timings. RF misses on E03 and E05 now score zero. Only empty pairs have undefined F1. All 20 HOG candidate and crop pairs reproduced the original TP, FP and FN counts. The SHA-256 column identifies the replay predictions. Original prediction coordinates were not retained, so the fingerprints cannot establish exact coordinate equality with the first run.

The [per-item CSV](../evaluation/week5_evaluation_results.csv) matches the [executed notebook](../notebooks/week5_model_selection.ipynb) on scores and fingerprints. The [original totals](../evaluation/week5_evaluation_summary.json), [replay environment and timing](../evaluation/week5_verification.json), [runner](../scripts/week5_model_selection.py) and [reproduction guide](../notebooks/week5_model_selection.md) document the two runs. The public exports omit label coordinates, raw predictions and per-item reference counts.

### Source record

Library documentation checked 20 December 2026 includes [OpenCV HOG](https://docs.opencv.org/4.x/d5/d33/structcv_1_1HOGDescriptor.html), [OpenCV licence](https://opencv.org/license/), [LinearSVC](https://scikit-learn.org/1.8/modules/generated/sklearn.svm.LinearSVC.html), [Random Forest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html) and [scikit-learn licence](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING). The [RT-DETR model card](https://huggingface.co/PekingU/rtdetr_r50vd) was rechecked on 21 December 2026.
