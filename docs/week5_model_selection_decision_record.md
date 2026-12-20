# SmartPark AI - Model Selection Decision Record (MSDR)

**Version:** 1.2  
**Prepared:** 20 December 2026  
**Owner:** Chua Le Jun  
**Decision:** **PROVISIONAL - HOG + Linear SVM is the preferred development baseline. Final model and system acceptance remain HOLD.**

> This report records two completed local model runs on the same ten-item test. It distinguishes vehicle detection from parking-bay occupancy. The reviewed pilot annotations are not claimed as independent ground truth.

## 1. Decision context and Topic 2-4 traceability

SmartPark AI is a computer-vision prototype for a miniature parking layout. It is intended to help drivers or visitors find an available bay and help operators monitor occupancy. It is not a live shopping-centre deployment and does not control real vehicles.

The Topic 5 model-level task is **detecting miniature toy cars in camera images**. Car boxes are an upstream input to the wider system, not the complete SmartPark function.

| Topic 2 ID | Relevance to model selection | Existing acceptance target |
|---|---|---|
| FR1 | Vehicle boxes support bay-occupancy estimation. | Validate each bay state against manually labelled held-out frames. |
| FR2 | Vehicle boxes support tracking across frames. | Validate identity association on annotated clips. |
| FR3-FR5 | Detection supports bay updates, vacant-only selection and guidance. | Never recommend occupied or unknown bays; display the correct bay/location. |
| NFR1 | Frame-to-result latency. | p95 <= 2.0 s over at least 100 frames. |
| NFR2 | Parking-bay occupancy correctness. | Macro-F1 >= 0.90 on held-out labelled bay observations. |
| NFR3 | Tracking consistency. | Correct track-association rate >= 90% on annotated clips. |
| NFR4 | Operational reliability. | At least 19/20 repeated sequences complete without crash, input loss or missing output. |
| RAI1 | Prevent false-vacant status or unsafe recommendations. | Zero false-vacant events in at least 100 labelled occupied-bay observations; unknown remains unavailable. |
| RAI2 | Prevent guidance from incorrect or unconfirmed tracks. | Zero such guidance events in tested clips. |
| RAI3 | Minimise footage retention and incidental personal information. | Zero privacy-violating retained files in a review sample of at least 100. |

**Architecture boundary.** Topic 2 defines camera input, a privacy boundary, a generic vision capability, a defined bay layout, temporary track/bay state, guidance logic, responsible checks and a separate evaluation process. It did not select a detector or tracker. The detectors compared here only propose vehicle boxes; tracking, occupancy classification, bay-state transitions and safe guidance remain separate application functions.

**Topic 3 and Topic 4 evidence.** The audited pipeline release is `week3-fyp-v1`. Its matching artefacts are `data/processed/image_manifest.csv`, `data/week3_manifest.json` and `data/pipeline_v1/images/pipeline_manifest.json`. The reviewed private manifest SHA-256 is `11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612`. Topic 3 prepared 285 references (85 detector-pilot images and 200 replay frames). Topic 4 retained all 285 records, reported zero validation failures across seven checks and a **GO for offline prototype development and replay**. That gate does not establish independent accuracy or tracking/safety performance.

**Data limitation.** The original car boxes are model-assisted, visually reviewed pilot annotations. Replay occupancy and track values are prototype telemetry. The ten-item results therefore measure agreement with the reviewed pilot boxes; they are not a fully independent benchmark. The ten crops are derived from five underlying frames across two source aliases (D01 and D05), so they do not represent ten independent recordings.

## 2. Build / buy / adopt / adapt decision

| Path | Decision | Rationale |
|---|---|---|
| Build | **Build and compare two task-specific HOG classifiers: Linear SVM and Random Forest.** | Both use the same local HOG features and the same D03/D04 training windows. This provides a reproducible baseline without a hosted service. |
| Buy / consume | Not selected. | A hosted API is not required by the local/offline architecture. Sending private miniature-camera footage to an external service is unnecessary at this stage. |
| Adopt | **Retain RT-DETR R50vd as a pretrained third candidate for a later run.** | Its official model card documents object detection and Apache-2.0. It was not executed here; no score is claimed. |
| Adapt | Defer. | Fine-tuning is not justified until independent labels, a session-separated dataset and a stronger validated baseline are available. |

## 3. Candidate evidence and seven-axis comparison

### Candidate inventory

| Candidate | Exact method / model and task | Access path and licence | Status |
|---|---|---|---|
| A | **HOG + Linear SVM** - project-built car-window classifier using OpenCV HOG and scikit-learn `LinearSVC`. | Local CPU; OpenCV 4.13.0 Apache-2.0; scikit-learn 1.8.0 BSD 3-Clause. | **Tested: 10/10.** |
| B | **HOG + Random Forest** - project-built classifier using the same HOG features and `RandomForestClassifier`. | Local CPU; same OpenCV and scikit-learn licences as A. | **Tested: 10/10.** |
| C | **PekingU/rtdetr_r50vd** - RT-DETR ResNet-50 object detector published by Peking University. | Intended local Transformers inference; model card states Apache-2.0. First download requires internet access. | **Not Tested:** package-index DNS failure prevented dependency installation and checkpoint download. |

### Seven engineering axes

| Axis | A - HOG + Linear SVM | B - HOG + Random Forest | C - RT-DETR R50vd |
|---|---|---|---|
| Data privacy / provider handling | Training and inference are local; private footage stays in approved storage. | Same local handling as A. | Intended local inference; not executed and no external upload planned. |
| Lineage / transparency / licence | Training images trace to D03/D04; OpenCV Apache-2.0 and scikit-learn BSD 3-Clause. | Same training data and library licences; seed and classifier settings recorded. | Public model card and Apache-2.0 identified; checkpoint revision unavailable because weights were not obtained. |
| Performance evidence | Measured F1 0.490; median 86.95 ms/crop. | Measured F1 0.583; median 671.93 ms/crop. | No SmartPark result; general public benchmarks are not comparable to this miniature set. |
| Functionality required by architecture | Vehicle boxes from a HOG sliding-window detector; no tracking or bay logic. | Vehicle boxes from HOG sliding windows classified by RF; no tracking or bay logic. | General object-detection boxes; tracking and parking-state logic remain separate. |
| Control / deployment flexibility | Local, deterministic configuration; relatively low inference complexity. | Local and configurable; multi-scale scoring has a higher compute cost. | Local CPU/GPU route is documented; runtime compatibility is not verified in this environment. |
| Cost / TCO evidence | No hosted API fee; training/inference measured; electricity, labour and hardware allocation not measured. | Same cost treatment as A. | No hosted fee planned; download, runtime and hardware cost not measured. |
| Engineering / operational effort | Moderate: HOG features, SVM training, sliding-window detection and NMS. | Higher: same feature preparation plus multi-scale RF scoring, probability threshold and NMS. | Higher setup: Transformers/PyTorch dependencies, checkpoint download, class mapping and runtime checks. |

**Official sources checked 20 December 2026:** [OpenCV HOGDescriptor API](https://docs.opencv.org/4.x/d5/d33/structcv_1_1HOGDescriptor.html); [OpenCV licence](https://opencv.org/license/); [scikit-learn LinearSVC API](https://scikit-learn.org/1.8/modules/generated/sklearn.svm.LinearSVC.html); [RandomForestClassifier API](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html); [scikit-learn licence](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING); [PekingU RT-DETR R50vd model card](https://huggingface.co/PekingU/rtdetr_r50vd).

## 4. Hard constraints and shortlist

| ID | Constraint | Evidence / threshold | Stage and status |
|---|---|---|---|
| H1 - Topic 4 / RAI3 | Use approved miniature-project data and local processing; no unapproved external transmission. | Topic 4 GO for offline development/replay; A/B ran locally. | Before evaluation: **PASS** for A/B. C has a documented local route but was not executed. |
| H2 - FR1 | Candidate must support image-based vehicle detection and return boxes usable downstream. | A/B output car boxes; C's model card documents object detection. | Before evaluation: **PASS** for A/B; documentary capability for C. |
| H3 - permitted use | Identify the code/model licence and permitted access route. | OpenCV Apache-2.0; scikit-learn BSD 3-Clause; C model card Apache-2.0. | Before evaluation: **PASS**, subject to retaining notices and checking dependency licences for redistribution. |
| H4 - NFR2 / RAI1 | Bay occupancy macro-F1 >= 0.90 and zero false-vacant events. | Requires separate bay-state labels and downstream evaluation. | During system evaluation: **PENDING**. |
| H5 - NFR1 | Full frame-to-result p95 <= 2.0 s over >=100 frames. | Requires camera-to-result measurement on target hardware. | During system evaluation: **PENDING**. |
| S1 - NFR3 | Prefer higher detection quality; later track association target >=90%. | Same 10-item detection metric for A/B; separate tracker test required. | During evaluation: comparative only. |
| S2 - operational effort | Prefer practical local deployment with manageable latency and maintenance. | Training and per-crop inference times measured; full TCO not measured. | Before/during evaluation: comparative only. |

A and B passed the documented local-data, modality and software-licence checks and were eligible for the mini evaluation. C is documentary-only and explicitly Not Tested, not a failed model. H4 and H5 are measured at system level later; they are not marked PASS on the basis of detector results.

## 5. Ten-item private mini evaluation

**Question.** Which trained local HOG classifier gives the more useful vehicle-box quality / latency trade-off on the same ten miniature-parking crops?

**Coverage.** `evaluation/week5_private_eval.json` contains six ordinary vehicle crops (E01-E06), two dense-scene crops (E07-E08) and two no-car road-region negative controls (E09-E10). The positive crops contain 51 reference boxes. They are crops from five source frames across D01 validation and D05 test groups, not ten independent recordings.

**Training/evaluation separation.** Both models use the same 201 positive and 1,801 negative HOG windows extracted from 17 original D03/D04 development board images. Evaluation crops come from D01/D05, separate source aliases from training. No evaluation crops were used for training. The sample remains too small for a generalisation claim.

**Ground truth and scoring.** The source boxes come from the matching records in the private archive `manifest.json`. `evaluation/week5_source_lineage.json` links 17 training images and five evaluation source frames to the audited Topic 3 manifest. The runner verifies the private manifest fingerprint and SHA-256 hashes for training/evaluation images before using them. Boxes are class 0 (`car`) in YOLO-normalised centre-x, centre-y, width and height format. Predictions are matched one-to-one at IoU >= 0.50. Matched pairs are TP; unmatched predictions FP; unmatched reference boxes FN. The negative-control crops count false detections as FP. Labels remain model-assisted and visually reviewed, not fully independent manual ground truth.

**Controlled settings.** Both models use the same HOG descriptor: 48x96 window, 16x16 block, 8x8 block stride, 8x8 cell and 9 bins, with greyscale histogram equalisation. SVM: `LinearSVC(C=0.005, class_weight="balanced", random_state=3563, max_iter=10000, dual="auto")`. Random Forest: 60 trees, maximum depth 12, minimum leaf size 2, `max_features=0.08`, balanced class weights, seed 3563; sliding windows 40x88, 48x96 and 56x112 at 16-pixel stride, probability threshold 0.65 and NMS IoU 0.25. These settings were fixed for the run; no threshold sweep was performed on the ten test crops.

**Runtime and measurement boundary.** Python 3.13.5, OpenCV 4.13.0, scikit-learn 1.8.0 and NumPy 2.3.5; shared virtualised AMD EPYC 9V74 CPU environment, 5 logical CPUs and approximately 5.81 GB memory available. This is not the user's laptop. Timing covers per-crop detector processing only; model training, ZIP reading, image decoding and output writing are excluded. Training time is reported separately.

## 6. Results, failures and cost

### Aggregate results

| Measure | A - HOG + Linear SVM | B - HOG + Random Forest |
|---|---:|---:|
| Planned / attempted / completed / scored | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 |
| Execution errors | 0 | 0 |
| TP / FP / FN | 25 / 26 / 26 | 21 / 0 / 30 |
| Precision | 0.490 | **1.000** |
| Recall | **0.490** | 0.412 |
| F1 | 0.490 | **0.583** |
| Median detector latency per crop | **86.95 ms** | 671.93 ms |
| Training time | **0.383 s** | 1.198 s |

RF produced no false-positive boxes in this small sample and achieved higher F1, but missed 30 of 51 labelled cars. SVM detected more cars (higher recall) and was approximately 7.7 times faster by median per-crop latency, but generated 26 false positives. Both produced zero detections on the two negative controls; precision/recall are undefined for an item with no reference boxes and no predictions, rather than being treated as 1.0.

### Scenario results

| Scenario | A - SVM (TP/FP/FN; F1) | B - RF (TP/FP/FN; F1) |
|---|---|---|
| Ordinary vehicle crops (E01-E06) | 18 / 18 / 18; 0.500 | 17 / 0 / 19; 0.642 |
| Dense scenes (E07-E08) | 7 / 8 / 8; 0.467 | 4 / 0 / 11; 0.421 |
| Negative controls (E09-E10) | 0 / 0 / 0; N/A | 0 / 0 / 0; N/A |

**Failure interpretation.** SVM is more permissive and faster, with a false-positive trade-off. RF is conservative at the fixed 0.65 probability threshold: it avoids false detections in this sample but misses many vehicles, particularly in dense scenes. A missed vehicle must never be translated automatically into a vacant bay; downstream logic must preserve unknown states and require independent bay-state confirmation.

**RT-DETR access exception.** On 20 December 2026, `python -m pip index versions transformers -vvv --retries 0 --timeout 5` attempted to fetch `https://pypi.org/simple/transformers/` and failed with `Temporary failure in name resolution`. Transformers was not installed and no RT-DETR checkpoint was downloaded. RT-DETR is Not Tested and has no inference score or latency. The exact blocker and recovery action are recorded in `docs/week5_access_attempt.md`.

**Cost / TCO.** No hosted API fee was incurred for A/B; no hosted API was used. OpenCV and scikit-learn are open-source dependencies with Apache-2.0 and BSD 3-Clause licence terms respectively; retain the required notices. Electricity, compute invoice, staff annotation/engineering time and hardware depreciation were not measured (N.V.). Zero API cost does not mean zero total cost. The evaluation host is a shared virtualised CPU environment, not a purchase or target-laptop quote. RT-DETR download and runtime costs are unmeasured.

**Acceptance boundary.** These are object-detection scores against reviewed pilot boxes, not Topic 2 parking-bay occupancy macro-F1. NFR1 p95 over >=100 full frames, NFR2 bay-state accuracy, RAI1 zero false-vacant checks, NFR3 tracking association, RAI2 safe-guidance checks, NFR4 20-run reliability and RAI3 privacy-retention review remain outstanding.

## 7. Selection and adaptation decision

**Provisional development preference: Candidate A - HOG + Linear SVM.** RF achieved higher F1 (0.583 vs 0.490) and precision (1.000 vs 0.490), but was much slower and had lower recall (0.412 vs 0.490). SVM is preferred for the next offline development step because its higher recall and approximately 7.7x lower median detector latency are more useful for a fast proposal stage. This is not approval to issue parking guidance. RF remains a precision-oriented comparator.

**Final model/system acceptance: HOLD.** Neither detector has sufficient evidence to approve vacancy decisions. The evaluation labels are not independent and the test does not measure occupancy macro-F1 or zero false-vacant behaviour. RT-DETR remains untested. Preserve unknown/uncertain bay states and block guidance unless occupancy and track identity are confirmed by the wider system.

**Intervention.** Keep SVM as the local development baseline and RF as the precision-oriented alternative. Run RT-DETR on the same ten items in an internet-enabled approved runtime. Obtain more independently labelled sessions with varied camera positions, lighting and occlusion, split by recording session. Diagnose errors on a separate validation set before adjusting thresholds; do not tune on the ten evaluation items. Defer fine-tuning until a persistent gap and adequate governed data are evidenced. RAG/LLM fine-tuning is not applicable to this vision task.

## 8. Revisit triggers and evidence register

Revisit the decision when (1) RT-DETR or another eligible detector is run on the same inputs; (2) new independent, session-separated labels become available; (3) occupancy macro-F1 fails 0.90 or any false-vacant event occurs; (4) full-system p95 exceeds 2.0 seconds over the 100-frame test; (5) tracking association is below 90% or guidance uses an unconfirmed track; or (6) the Topic 4 gate, privacy scope, data permissions or model licence changes.

**MSDR version:** 1.2 | **Date:** 20 December 2026 | **Owner:** Chua Le Jun.  
**Evidence:** Topic 2 requirements/evaluation/architecture; Topic 3 image index and manifests; Topic 4 quality report and GO gate; ten-item specification; per-item results CSV; aggregate summary JSON; source-lineage JSON; reproducible HOG-SVM/HOG-Random-Forest runner; official model/library documentation and dated RT-DETR access log.

Supporting artefacts: `evaluation/week5_private_eval.json`, `evaluation/week5_source_lineage.json`, `evaluation/week5_evaluation_results.csv`, `evaluation/week5_evaluation_summary.json`, `scripts/week5_model_selection.py`, `scripts/week5_run_rtdetr.py`, `notebooks/week5_model_selection.ipynb`, `notebooks/week5_model_selection.md` and `docs/week5_access_attempt.md`.

**Limitations.** Ten crops represent five frames from two source aliases. Pilot labels are model-assisted and visually reviewed, not independent manual ground truth. Timing was measured on a shared CPU rather than the target laptop. No claim is made about real-car-park generalisation, final occupancy accuracy, tracking quality, production readiness or full-system acceptance.
