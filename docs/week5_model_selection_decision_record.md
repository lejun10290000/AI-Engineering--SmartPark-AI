# SmartPark AI — Model Selection Decision Record (MSDR)

**Version:** 1.0  
**Prepared:** 20 December 2026  
**Owner:** Chua Le Jun  
**Project:** SmartPark AI — Computer Vision-Based Parking Occupancy Detection and Vehicle Tracking  
**Decision status:** **HOLD for final model acceptance; HOG-SVM is the provisional development baseline**

> This record is specific to the existing SmartPark AI repository. It reuses Topics 2–4 evidence and does not copy the illustrative EduAdvisor results. No model scores, timings or costs are claimed until they are measured on the same private 10-item evaluation set.

## 1. Decision context and traceability

SmartPark AI is a computer-vision prototype for a miniature parking layout. It must identify occupied/vacant bays, maintain temporary vehicle tracks, update bay status, and provide basic guidance to an available bay. The intended users are drivers/visitors and parking operators. It is not a live shopping-centre deployment and does not control vehicles.

### Topic 2 requirements carried forward

| ID | Requirement / selection relevance | Existing acceptance target |
|---|---|---|
| FR1 | Identify each defined bay as occupied or vacant from camera frames. | Check against manually labelled test frames. |
| FR2 | Detect and maintain temporary vehicle tracks across consecutive frames. | Check against annotated clips. |
| FR3 | Update a bay when a tracked vehicle enters/leaves its boundary. | Correct before/after bay-state transition. |
| FR4 | Return at least one bay whose latest state is vacant, or report none. | Never recommend occupied or unknown bays. |
| FR5 | Display selected bay ID and location/direction. | Match the defined miniature layout. |
| NFR1 | Frame-to-result latency. | 95th percentile ≤ 2.0 seconds across at least 100 frames. |
| NFR2 | Occupancy correctness. | Macro-F1 ≥ 0.90 on held-out labelled frames. |
| NFR3 | Tracking consistency. | Correct track-association rate ≥ 90% across annotated clips. |
| NFR4 | Operational reliability. | At least 19/20 repeated sequences complete without crash, input loss or missing output. |
| RAI1 | Prevent false-vacant status/recommendation; unknown must remain unknown. | 0 false-vacant events in at least 100 labelled occupied-bay observations. |
| RAI2 | Do not guide using incorrect, mismatched or unconfirmed vehicle tracks. | 0 such guidance events in tested clips. |
| RAI3 | Minimise camera footage and avoid retaining incidental personal information. | 0 privacy-violating retained files in a review sample of at least 100. |

### Architecture and implementation boundary

The Topic 2 architecture specifies camera input, a privacy boundary, a generic vision AI capability, a defined parking layout, temporary parking/track state, availability and guidance logic, responsible output checks, and a separate evaluation process. It deliberately did not select a particular detector, tracker, framework, database, camera or cloud service.

For Topic 5, the model-level task is **vehicle/object detection on images from the miniature car park**. Detection is only one component: parking-bay occupancy logic, multi-frame vehicle tracking, bay-state transitions and safe guidance remain application-level capabilities and must not be attributed to a detector alone.

### Topic 3–4 data provenance and gate

- Topic 3 release: `week3-fyp-v1`.
- Prepared index: `data/processed/image_manifest.csv`; lineage manifest: `data/week3_manifest.json`; run manifest: `data/pipeline_v1/images/pipeline_manifest.json`.
- Audited input fingerprint (SHA-256): `11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612`.
- 285 prepared references: 85 detector-pilot images and 200 annotated replay frames, across five replay sessions (19–21 November 2026).
- Topic 4 reports 285/285 records retained, zero validation failures across seven checks, 24 bay IDs, and **GO for offline prototype development and replay**.
- Topic 4 explicitly says independent accuracy and formal tracking/safety evaluation require independent labels and new held-out recordings.

**Data limitation:** detector boxes are model-assisted and visually reviewed pilot annotations; replay bay/track values are prototype telemetry. These are useful for development, inspection and replay, but are not independent ground truth for claiming model accuracy or tracking performance. Some replay frames may show an operator's hands or hair; keep image content in approved storage and do not publish raw images or source mappings.

**Topic 5 evaluation scope:** use approved miniature-parking images only. Before scoring the 10-item evaluation, create a separate set of 10 selected image references from an authorised capture split and manually verify vehicle bounding boxes/classes (and, where relevant, bay state) without using either candidate's predictions as labels. Split by source recording/session, not adjacent frames, to reduce leakage. If that independent annotation set is not available, do not present the mini evaluation as completed.

## 2. Build / buy / adopt / adapt position

| Path | SmartPark AI judgement | Rationale |
|---|---|---|
| Build | **Build and test a small HOG + Linear SVM detector as a local baseline.** | It can use the current project-labelled car crops and runs locally without a hosted endpoint. |
| Buy / consume | Not selected. | A hosted API is not required by the Topic 2 architecture and is unnecessary for the current offline-development gate. |
| Adopt | **Retain RT-DETR R50vd as a documented pretrained alternative.** | The official model card identifies object detection and Apache-2.0. It was not executed in this runtime; no score is claimed. |
| Adapt | Defer. | Fine-tuning is not justified until independent labels, a session-separated training/validation split and a stronger baseline exist. |

A second, non-learning candidate uses empty-board reference difference and contour filtering. It is a fixed-scene baseline rather than a general object detector.

## 3. Candidate evidence and inventory

| Candidate | Exact method / model | Access path | Licence / evidence | Test status |
|---|---|---|---|---|
| A | HOG features + sklearn.svm.LinearSVC | Local CPU inference using OpenCV HOG and scikit-learn | OpenCV 4.13.0: Apache-2.0; scikit-learn: BSD-3-Clause. Training source aliases D03/D04 only. | **Tested: 10/10 items** |
| B | Empty-board reference difference + contour filtering | Local CPU image processing; D02 empty-board image used as background reference | OpenCV 4.13.0: Apache-2.0. | **Tested: 10/10 items** |
| C | PekingU/rtdetr_r50vd (RT-DETR R50vd) | Local Transformers inference | Official [Hugging Face model card](https://huggingface.co/PekingU/rtdetr_r50vd) identifies object detection and Apache-2.0. | **Not Tested** — package/model download blocked by DNS/network access in the current runtime. |

### Seven engineering axes

| Axis | A — HOG + Linear SVM | B — Empty-template difference | C — RT-DETR R50vd |
|---|---|---|---|
| Data privacy / provider handling | Local CPU training and inference; private images stay local. | Local image comparison; private images stay local. | Intended local inference; no hosted API needed. Not executed here. |
| Lineage / transparency / licence | Training inputs trace to D03/D04 and their model-assisted annotations. OpenCV Apache-2.0; scikit-learn BSD-3-Clause. | Reference image traces to D02. OpenCV Apache-2.0. | Public model card and Apache-2.0 identified; exact downloaded revision not captured because weights were not obtained. |
| Performance evidence | Measured: precision 0.490, recall 0.490, F1 0.490; median 110.70 ms/crop. | Measured: precision 0.319, recall 0.294, F1 0.306; median 20.89 ms/crop. | No SmartPark private-set result; public COCO benchmarks are not comparable. |
| Functionality required by architecture | Produces vehicle boxes; parking logic and tracking remain separate. | Produces foreground contour boxes for a fixed view; no persistent tracking. | General detection boxes; tracking and parking logic remain separate. |
| Control / deployment flexibility | Fully local and configurable, but limited by window size, training examples and thresholds. | Fully local and fast, but depends on a stable empty-scene reference. | Local CPU/GPU route; higher dependency and checkpoint footprint. |
| Cost / TCO evidence | No hosted-call cost; full setup, annotation and maintenance costs N.V. | No hosted-call cost; reference capture/maintenance cost N.V. | No hosted-call cost for local inference; download/runtime cost not measured. |
| Engineering / operational effort | Moderate: labelled crops, negative windows, training and NMS settings. | Low setup but sensitive to camera, lighting and background changes. | Higher setup: Transformers/PyTorch, model download, class mapping and resource checks. |

## 4. Hard constraints and pre-evaluation filter

| ID | Constraint | Evidence / threshold | Verification stage |
|---|---|---|---|
| H1 — RAI3 / Topic 4 gate | Approved miniature-parking input and authorised local runtime; no unapproved external upload. | Topic 4 GO for offline development/replay; A/B ran locally. | Before evaluation |
| H2 — FR1 | Image-based vehicle detection or suitable vehicle proposal capability. | Verified by implementation and ten-item execution for A/B; C capability documented in model card. | Before evaluation |
| H3 — licence / access | Code/weights have an identified permitted-use route. | A: Apache-2.0 + BSD-3-Clause libraries; B: Apache-2.0 library; C: Apache-2.0 model card. | Before evaluation |
| H4 — NFR2 / RAI1 | Bay occupancy macro-F1 >= 0.90 and zero false-vacant events. | **Pending** — the mini test measures vehicle boxes, not parking-bay classification. | During system evaluation |
| H5 — NFR1 | Full frame-to-result p95 latency <= 2.0 seconds over at least 100 frames. | **Pending** — current timings cover per-crop detector processing only. | During system evaluation |
| S1 — NFR3 | Prefer higher track association (target >= 90%). | Requires a fixed tracker and annotated clips. | During evaluation |
| S2 — operational effort / TCO | Prefer simpler local operation and lower compute/maintenance burden. | Record setup, runtime, hardware and maintenance assumptions. | Before / during evaluation |

### 4.1 Pre-evaluation outcome

| Candidate | H1: local handling | H2: capability | H3: licence/access | Outcome |
|---|---|---|---|---|
| A — HOG + Linear SVM | PASS | PASS | PASS, retain library notices | **Eligible and tested** |
| B — Empty-template difference | PASS | PASS as a fixed-scene proposal baseline | PASS, retain OpenCV notice | **Eligible and tested** |
| C — RT-DETR R50vd | PASS for intended local route | PASS by model-card description | PASS provisionally; Apache-2.0 | **Documentarily eligible; Not Tested due to access blocker** |

## 5. Private mini-evaluation specification

### 5.1 Evaluation question

Which local candidate produces more useful car bounding-box detections on the miniature-parking crops under the same ten inputs and IoU scoring rule?

### 5.2 Ten-item set and coverage

The ten entries in evaluation/week5_private_eval.json reference private ZIP members and crop coordinates. Raw images are not committed to GitHub.

| IDs | Source | Crop / scenario | Reference cars |
|---|---|---|---:|
| E01-E02 | D05 parking_00_00000.jpg | Left and right halves of ordinary board view | 12 combined |
| E03-E04 | D05 parking_01_30000.jpg | Left and right halves; changed positions | 12 combined |
| E05-E06 | D05 parking_02_37400.jpg | Left and right halves; varied positions | 12 combined |
| E07-E08 | D01 older_00_00000.jpg | Left and right halves; denser layout | 15 combined |
| E09-E10 | D01 older_01_31500.jpg | Two negative road-region crops; no target cars | 0 |

The positive crops contain 51 reference car boxes. The ten items cover ordinary, dense and negative/background cases. They come from five underlying frames across two source aliases, so they are not ten independent sessions.

### 5.3 Ground truth and scoring

Ground-truth boxes are read from the matching source record in the archive manifest.json. Class 0 (car) uses YOLO-normalised centre-x, centre-y, width and height coordinates. The runner converts them to pixel xyxy and clips them to each crop.

Predicted car boxes are matched one-to-one to reference boxes at **IoU >= 0.50**. A match is TP, an unmatched prediction FP and an unmatched reference box FN. Aggregate precision, recall and F1 are calculated from total TP/FP/FN. The two road crops have no target cars, so all predicted car boxes there count as false positives.

**Ground-truth limitation:** The archive describes the original boxes as “model-assisted visually reviewed car boxes”. Selected image/box overlays were visually spot-checked on 20 December 2026, but every box was not independently relabelled from scratch. Results measure agreement with the reviewed pilot annotations, not definitive independent truth.

### 5.4 Controlled conditions

- Both executed candidates used the same ten crop inputs, source annotations, vehicle class and IoU threshold (0.50).
- Candidate A was trained on D03/D04 full-board detector images only: 201 positive car windows and 1,801 negative windows.
- Candidate B used the separate D02 empty-board reference; no D01/D05 evaluation crop was used as its reference.
- Both ran on CPU. Timing covers per-crop detector processing only; ZIP reading, image decoding, SVM training and output writing are excluded.
- Runtime: Python 3.13.5, OpenCV 4.13.0, scikit-learn 1.8.0. Exact host CPU model was not captured.
- Private images, ZIP and source mapping are not included in the public repository.

## 6. Controlled execution results and failure analysis

### 6.1 Aggregate results

| Measure | A — HOG + Linear SVM | B — Empty-template difference |
|---|---:|---:|
| Planned items | 10 | 10 |
| Attempted / completed / scored | 10 / 10 / 10 | 10 / 10 / 10 |
| Execution errors | 0 | 0 |
| True positives (TP) | 25 | 15 |
| False positives (FP) | 26 | 32 |
| False negatives (FN) | 26 | 36 |
| Precision | **0.490** | 0.319 |
| Recall | **0.490** | 0.294 |
| F1 | **0.490** | 0.306 |
| Median detector latency per crop | 110.70 ms | **20.89 ms** |
| Device | CPU | CPU |
| Cost / TCO | No hosted-call cost; full TCO N.V. | No hosted-call cost; full TCO N.V. |

A achieved higher detection quality; B had lower median per-crop latency. A still missed 26 of 51 reference boxes and generated 26 false positives. B missed 36 boxes and generated 32 false positives.

### 6.2 Failure analysis

- **HOG + Linear SVM:** The best of the two tested baselines, but precision and recall are both approximately 0.49. This is not sufficient evidence to approve it for parking guidance.
- **Empty-template difference:** Faster, but weaker. It is sensitive to differences between the empty reference and evaluation scenes, including framing, lighting and background variation. The visual output shows background/road differences becoming candidate boxes.
- **RT-DETR R50vd:** Not Tested. Installing the Transformers dependency in the current runtime failed because the package index could not be resolved (DNS/network unavailable). No weights were downloaded and no score/latency was fabricated. Recovery: run scripts/week5_run_rtdetr.py in an internet-enabled local or approved Colab environment on the same inputs.

### 6.3 Acceptance checks

These detection F1 values are **not** Topic 2 parking-bay occupancy macro-F1. NFR2 and RAI1 remain unresolved until the system predicts bay states against independently labelled frames and is checked for false-vacant events.

The measured median crop times are not NFR1 results. NFR1 requires p95 frame-to-result latency across at least 100 frames using the complete camera/processing setup. Tracking (NFR3/RAI2), reliability (NFR4) and privacy-retention (RAI3) were not measured in this mini evaluation.

## 7. Selected model and trade-offs

**Provisional development preference: Candidate A — HOG + Linear SVM.** It achieved higher precision, recall and F1 than Candidate B on the same ten items. It is the more useful current baseline to retain for further offline detector experiments.

**Final model acceptance: HOLD.** An F1 of 0.490 against model-assisted pilot annotations is not enough to approve a detector for parking occupancy and guidance. Candidate C (RT-DETR) also remains untested. Independent labels and all relevant occupancy, tracking, safety, latency, reliability and privacy tests remain outstanding.

The accepted trade-off is that HOG-SVM takes longer per crop than empty-reference differencing (110.70 ms versus 20.89 ms median) but gives higher detection quality on this small sample. This is preferred for further investigation, not production acceptance.

## 8. Adaptation / intervention decision

- Retain HOG-SVM as a reproducible baseline and inspect false positives/false negatives before changing the model.
- Run RT-DETR R50vd on the same ten items when an internet-enabled runtime is available.
- Prepare new independently labelled miniature-parking sessions, split by whole recording session. Do not treat the current model-assisted pilot annotations as the only source of truth.
- Consider fine-tuning only after a persistent detection gap is demonstrated and a sufficient independently labelled training/validation set exists.
- RAG and LLM fine-tuning are not applicable to this computer-vision task.

## 9. Revisit / swap triggers

1. RT-DETR or another eligible local detector is run on the same ten items.
2. New independently labelled and session-separated footage becomes available.
3. Occupancy evaluation is completed against NFR2 macro-F1 >= 0.90 and RAI1 zero false-vacant events.
4. Full-system p95 latency exceeds 2.0 seconds or fails the NFR1 method.
5. Tracking association is below 90%, or guidance is issued from an incorrect/unconfirmed track.
6. Topic 4 gate, privacy permissions, data provenance, model licence or deployment constraints change.

## 10. Decision version and evidence register

**MSDR version:** 1.0  
**Prepared:** 20 December 2026  
**Owner:** Chua Le Jun  
**Decision:** HOLD for final model acceptance; HOG-SVM is the provisional development baseline.  
**Runtime:** Python 3.13.5; OpenCV 4.13.0; scikit-learn 1.8.0; CPU.  
**Evidence:** Topics 2-4 repository artefacts; Topic 3 and pipeline manifests; Topic 4 report; private ten-item specification; per-item results CSV; aggregate summary JSON; reproducible local runner; official RT-DETR and library licence documentation.

### Supporting files

- evaluation/week5_private_eval.json — ten-item evaluation specification and crop references.
- evaluation/week5_evaluation_results.csv — actual per-item TP/FP/FN and detector latency for A/B.
- evaluation/week5_evaluation_summary.json — aggregate metrics, environment and RT-DETR Not Tested status.
- scripts/week5_model_selection.py — reproducible HOG-SVM and empty-template baseline evaluation.
- scripts/week5_run_rtdetr.py — optional local RT-DETR run; internet required for the initial model download.
- notebooks/week5_model_selection.ipynb — Colab/local reproduction notebook.
- notebooks/week5_model_selection.md — run instructions.

**Limitations:** The ten items cover five underlying frames from two source aliases, and the boxes retain model-assisted pilot provenance. The candidates are detector baselines, not a complete SmartPark system. No claim is made about real-car-park generalisation, final occupancy accuracy, tracking quality, production readiness or full-system acceptance.