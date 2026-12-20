# SmartPark AI — Model Selection Decision Record

**Version:** 1.3 | **Date:** 21 December 2026 | **Owner:** Chua Le Jun  
**Decision:** **PROVISIONAL — HOG + Linear SVM is the preferred development baseline. Final model/system acceptance remains HOLD.**

## 1. Decision context and Topic 2–4 traceability

SmartPark AI is a computer-vision prototype for a miniature parking layout. It is intended to help visitors find available bays and help operators monitor occupancy. It is not a live shopping-centre deployment and does not control real vehicles. The Topic 5 model-level task is **detecting miniature toy cars in camera images**. This experiment evaluates only the vehicle-detection component that supports **FR2**: it proposes car bounding boxes for downstream processing. It does **not** evaluate FR2's track continuity, FR1 parking-bay occupancy classification, or NFR2 occupancy macro-F1; tracking, occupancy, bay-state transitions and safe guidance remain separate application functions.

The decision traces to Topic 2 requirements: **FR1–FR5** cover occupancy, tracking, bay-state updates, vacant-only selection and guidance; **NFR1–NFR4** set p95 latency ≤2.0 seconds over ≥100 frames, occupancy macro-F1 ≥0.90, track association ≥90% and at least 19/20 successful repeated sequences; **RAI1–RAI3** require zero false-vacant events in at least 100 occupied-bay observations, zero guidance from incorrect/unconfirmed tracks and zero privacy-violating retained files in a 100-file review.

**Architecture boundary.** Topic 2 defines camera input, a privacy boundary, a generic vision capability, a defined bay layout, temporary track/bay state, guidance logic, responsible checks and a separate evaluation process. It did not select a detector or tracker. The models compared here only propose vehicle boxes; tracking, occupancy classification, bay-state transitions and safe guidance remain separate application functions.

**Topic 3–4 evidence.** The audited pipeline is `week3-fyp-v1`. Its traceability artefacts are `data/processed/image_manifest.csv`, `data/week3_manifest.json` and `data/pipeline_v1/images/pipeline_manifest.json`. The private manifest SHA-256 is `11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612`. Topic 3 prepared 285 references (85 detector-pilot images and 200 replay frames). Topic 4 retained 285/285 records, passed seven validation checks and gave **GO for offline prototype development and replay**. This gate does not establish independent accuracy or full tracking/safety performance.

**Data limitation.** The original car boxes are model-assisted, visually reviewed pilot annotations. Replay occupancy and track values are prototype telemetry. The ten-item results measure agreement with the reviewed pilot boxes, not an independent benchmark. The ten crops are derived from five source frames across D01 and D05, not ten independent recordings.

## 2. Build / buy / adopt / adapt

| Path | Decision | Reason |
|---|---|---|
| Build | **Build HOG + Linear SVM and HOG + Random Forest baselines.** | Both use the same local HOG features and D03/D04 training windows. |
| Buy / consume | Not selected. | A hosted API is not required by the offline architecture; private footage need not be sent externally. |
| Adopt | Retain **PekingU/rtdetr_r50vd** as a pretrained third candidate. | Its official model card documents object detection and Apache-2.0; it was not executed here. |
| Adapt | Defer fine-tuning. | Independent labels and a larger session-separated dataset are required before model adaptation is justified. |

## 3. Candidate evidence and seven engineering axes

### Candidate inventory

### Candidate A — HOG + Linear SVM v1
- **Developer / identity:** Custom SmartPark AI project implementation, trained at run time with scikit-learn `LinearSVC`; no separately versioned or persisted model checkpoint.
- **Task and input/output:** Vehicle-detection component supporting FR2. Input is a BGR image crop, converted to greyscale and histogram-equalised before HOG feature extraction. Output is proposed car bounding boxes `[x1, y1, x2, y2]`; it does not output occupancy states or track identities.
- **Access / licence / status:** Local CPU using `scripts/week5_model_selection.py`. OpenCV 4.13.0 (Apache-2.0) and scikit-learn 1.8.0 (BSD 3-Clause); retain notices. **Tested 10/10.**

### Candidate B — HOG + Random Forest v1
- **Developer / identity:** Custom SmartPark AI project implementation, trained at run time with scikit-learn `RandomForestClassifier`; no separately versioned or persisted model checkpoint.
- **Task and input/output:** Same FR2 vehicle-detection subtask and image-crop input as Candidate A. Uses shared HOG training features and multi-scale sliding windows. Output is proposed car bounding boxes `[x1, y1, x2, y2]`; it does not output occupancy states or track identities.
- **Access / licence / status:** Local CPU using `scripts/week5_model_selection.py`. OpenCV 4.13.0 (Apache-2.0) and scikit-learn 1.8.0 (BSD 3-Clause); retain notices. **Tested 10/10.**

### Candidate C — `PekingU/rtdetr_r50vd`
- **Developer / identity:** RT-DETR ResNet-50 object detector. The model card identifies **Yian Zhao and Sangbum Choi** as developers. The model ID is exact; checkpoint revision is **N.V.** because weights were not downloaded.
- **Task and input/output:** General object detection. Input is an RGB image/crop. Output includes predicted object labels, confidence scores and bounding boxes; the SmartPark runner would retain the `car` label for comparison.
- **Access / licence / status:** Intended local inference through Hugging Face Transformers using `scripts/week5_run_rtdetr.py`; Apache-2.0 model-card licence. **Not Tested:** package-index DNS failure prevented installation and checkpoint download.

- **Privacy/provider handling:** A and B run locally; private footage stays in approved storage. C is intended for local inference but was not executed.
- **Lineage/transparency/licence:** A and B trace to D03/D04 and use OpenCV Apache-2.0 plus scikit-learn BSD 3-Clause. C has a public Apache-2.0 model card; no downloaded revision is available.
- **Performance evidence:** A F1 0.490 and median 86.95 ms/crop; B F1 0.583 and median 671.93 ms/crop; C has no SmartPark result.
- **Required functionality:** A and B output vehicle boxes only. C is a general detector. None provides parking tracking or bay logic by itself.
- **Control/deployment:** A and B are configurable local CPU pipelines; RF multi-scale scoring is slower. C's local CPU/GPU route is documented but not verified.
- **Cost/TCO:** A and B incurred no hosted API fee; electricity, compute invoice, annotation labour and hardware allocation remain N.V. C's download/runtime costs are unmeasured.
- **Engineering effort:** A requires HOG/SVM, sliding windows and NMS; B adds multi-scale RF scoring; C requires Transformers/PyTorch, checkpoint download, class mapping and runtime checks.

**Official sources checked 20 December 2026:** [OpenCV HOGDescriptor API](https://docs.opencv.org/4.x/d5/d33/structcv_1_1HOGDescriptor.html); [OpenCV licence](https://opencv.org/license/); [scikit-learn LinearSVC](https://scikit-learn.org/1.8/modules/generated/sklearn.svm.LinearSVC.html); [RandomForestClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html); [scikit-learn licence](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING). **RT-DETR model-card identity/developer metadata rechecked 21 December 2026:** [PekingU/rtdetr_r50vd model card](https://huggingface.co/PekingU/rtdetr_r50vd), which identifies Yian Zhao and Sangbum Choi as developers and lists Apache-2.0.

## 4. Hard filters and soft priorities

| ID | Constraint | Evidence / status |
|---|---|---|
| H1 — Topic 4 / RAI3 | Approved miniature data and local processing; no unapproved external transmission. | **PASS for A/B:** Topic 4 GO for offline work and both ran locally. C has a documented local route but was not executed. |
| H2 — FR2 (vehicle-detection component only) | Image-based toy-car detection with usable bounding-box outputs; this filter does not assess FR2 track continuity. | **PASS for A/B for the detection subtask; documentary capability only for C.** Full FR2 tracking remains untested. |
| H3 — permitted use | Identify licence/access route. | **PASS for documented routes**, subject to retaining notices and checking dependency licences for redistribution. |
| H4 — NFR2 / RAI1 | Occupancy macro-F1 ≥0.90 and zero false-vacant events. | **PENDING:** requires separate labelled bay-state evaluation. |
| H5 — NFR1 | Full frame-to-result p95 ≤2.0 s over ≥100 frames. | **PENDING:** requires camera-to-result measurement on target hardware. |
| S1 — FR2 (detection component) | Prefer stronger vehicle-box detection quality for the next development step; do not infer track continuity from detector scores. | Compared on the ten-item detection task. NFR3 track association ≥90% remains a separate, untested system measure. |
| S2 — operations | Prefer practical local deployment and manageable latency/maintenance. | Training/per-crop latency measured; full TCO not measured. |

A and B passed the documented local-data, modality and library-licence checks and were eligible for the mini evaluation. C is documentary-only and Not Tested, not a failed model. H4/H5 are system-level targets and are not marked PASS on the basis of detector results.

## 5. Ten-item private mini evaluation

**Coverage.** `evaluation/week5_private_eval.json` contains six ordinary vehicle crops (E01–E06), two dense-scene crops (E07–E08) and two no-car road-region controls (E09–E10). The positive crops contain 51 reference boxes. They are crops from five source frames across D01 validation and D05 test groups, not ten independent recordings.

**Requirement mapping.** All ten specification items are mapped to **FR2 — vehicle-detection component only**. The measured output is car-box detection. It does not establish FR2's cross-frame tracking requirement, and it must not be reported as an FR1/NFR2 parking-bay occupancy result.

**Training/evaluation split.** Both models use the same 201 positive and 1,801 negative HOG windows extracted from 17 original D03/D04 development board images. Evaluation crops come from D01/D05, separate source aliases from training; no evaluation crop was used for training. The sample remains too small for generalisation claims.

**Ground truth/scoring.** Source boxes come from the private archive `manifest.json`; `evaluation/week5_source_lineage.json` links the 17 training images and five evaluation source frames to the audited Topic 3 manifest. The runner verifies the private manifest fingerprint and SHA-256 values before use. Boxes are class 0 (`car`) in YOLO-normalised centre-x, centre-y, width and height format. Predictions are matched one-to-one at IoU ≥0.50. Matches are TP; unmatched predictions FP; unmatched reference boxes FN. Negative controls count false detections as FP. Labels are model-assisted and visually reviewed, not fully independent manual ground truth.

**Fixed settings.** Both models use HOG 48×96 window, 16×16 block, 8×8 block stride, 8×8 cell and 9 bins, with greyscale histogram equalisation. SVM: `LinearSVC(C=0.005, class_weight="balanced", random_state=3563, max_iter=10000, dual="auto")`. RF: 60 trees, depth 12, minimum leaf 2, `max_features=0.08`, balanced class weights, seed 3563; windows 40×88, 48×96 and 56×112 at 16-pixel stride, probability threshold 0.65 and NMS IoU 0.25. No threshold sweep was performed on the ten test crops.

**Runtime.** Python 3.13.5, OpenCV 4.13.0, scikit-learn 1.8.0, NumPy 2.3.5; shared virtualised AMD EPYC 9V74 CPU, 5 logical CPUs and about 5.81 GB available memory. This is not the user's laptop. Per-crop timing excludes training, ZIP reading, image decoding and output writing. Training time is reported separately.

## 6. Results, failures and cost

| Measure | A — HOG + Linear SVM | B — HOG + Random Forest |
|---|---:|---:|
| Planned / attempted / completed / scored | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 |
| Execution errors | 0 | 0 |
| TP / FP / FN | 25 / 26 / 26 | 21 / 0 / 30 |
| Precision | 0.490 | **1.000** |
| Recall | **0.490** | 0.412 |
| F1 | 0.490 | **0.583** |
| Median latency per crop | **86.95 ms** | 671.93 ms |
| Training time | **0.383 s** | 1.198 s |

RF has higher F1 and no false-positive boxes in this sample, but misses 30 of 51 labelled cars. SVM detects more cars (higher recall) and is approximately 7.7 times faster by median latency, but generated 26 false positives. Both produce zero detections on the two negative controls; per-item precision/recall are undefined where there are neither reference boxes nor predictions.

| Scenario | A — SVM (TP/FP/FN; F1) | B — RF (TP/FP/FN; F1) |
|---|---|---|
| Ordinary crops E01–E06 | 18/18/18; 0.500 | 17/0/19; 0.642 |
| Dense scenes E07–E08 | 7/8/8; 0.467 | 4/0/11; 0.421 |
| Negative controls E09–E10 | 0/0/0; N/A | 0/0/0; N/A |

**Failure interpretation:** SVM is more permissive and faster, with a false-positive trade-off. RF is conservative at the fixed 0.65 threshold; it avoids false detections here but misses many vehicles, particularly in dense scenes. A missed vehicle must never be translated automatically into a vacant bay; downstream logic must preserve unknown states and require independent bay-state confirmation.

**RT-DETR access exception:** On 20 December 2026, `python -m pip index versions transformers -vvv --retries 0 --timeout 5` attempted to fetch `https://pypi.org/simple/transformers/` and failed with `Temporary failure in name resolution`. Transformers was not installed and no checkpoint was downloaded. RT-DETR is Not Tested and has no inference score or latency. See `docs/week5_access_attempt.md`.

**Cost/TCO:** No hosted API fee was incurred for A/B. OpenCV and scikit-learn have Apache-2.0 and BSD 3-Clause licence terms; retain notices. Electricity, compute invoice, annotation/engineering labour and hardware depreciation were not measured (N.V.). Zero API fee does not mean zero total cost. The evaluation host is a shared virtualised CPU, not a purchase or target-laptop quote. RT-DETR download/runtime cost is unmeasured.

**Acceptance boundary:** These are object-detection scores against reviewed pilot boxes, not parking-bay occupancy macro-F1. NFR1 p95 over ≥100 full frames, NFR2 bay-state accuracy, RAI1 zero false-vacant checks, NFR3 tracking association, RAI2 safe-guidance checks, NFR4 20-run reliability and RAI3 privacy-retention review remain outstanding.

## 7. Selected model and trade-offs

**Provisional preference: Candidate A — HOG + Linear SVM.** RF has higher F1 (0.583 vs 0.490) and precision (1.000 vs 0.490), but is much slower and has lower recall (0.412 vs 0.490). SVM is preferred for the next offline development step because its higher recall and roughly 7.7× lower median latency are more useful for a fast proposal stage. This is not approval to issue parking guidance. RF remains a precision-oriented comparator.

**Final model/system acceptance: HOLD.** Neither detector has sufficient evidence to approve vacancy decisions. Labels are not independent and the test does not measure occupancy macro-F1 or zero false-vacant behaviour. RT-DETR remains untested. Preserve unknown/uncertain bays and block guidance unless occupancy and track identity are confirmed by the wider system.

## 8. Adaptation / intervention decision

Keep SVM as the development baseline and RF as the precision-oriented alternative. Run RT-DETR on the same ten items in an internet-enabled approved runtime. Obtain more independently labelled sessions with varied camera positions, lighting and occlusion, split by recording session. Diagnose errors on a separate validation set before changing thresholds; do not tune on the ten test items. Defer fine-tuning until a persistent gap and adequate governed data are evidenced. RAG/LLM fine-tuning is not applicable to this vision task.

## 9. Revisit / swap triggers

Revisit the decision when RT-DETR or another candidate is tested; independent session-separated labels become available; occupancy macro-F1 falls below 0.90 or any false-vacant event occurs; full-system p95 exceeds 2.0 seconds over 100 frames; tracking falls below 90% or guidance uses an unconfirmed track; or the Topic 4 gate, permissions, privacy scope or licence changes.

## 10. Decision version and evidence register

**MSDR v1.3 | 21 December 2026 | Owner: Chua Le Jun.** Evidence includes Topic 2–4 artefacts, the ten-item specification, per-item CSV, aggregate summary, source-lineage JSON, reproducible runners, notebook, official documentation and RT-DETR access log.

Supporting files: `evaluation/week5_private_eval.json`, `evaluation/week5_source_lineage.json`, `evaluation/week5_evaluation_results.csv`, `evaluation/week5_evaluation_summary.json`, `scripts/week5_model_selection.py`, `scripts/week5_run_rtdetr.py`, `notebooks/week5_model_selection.ipynb`, `notebooks/week5_model_selection.md`, `docs/week5_access_attempt.md` and `docs/week5_supporting_evidence.md`.

**Limitations:** Ten crops represent five frames from two source aliases. Pilot labels are model-assisted and visually reviewed, not independent manual ground truth. Timing was measured on a shared CPU rather than the target laptop. No claim is made about real-car-park generalisation, final occupancy accuracy, tracking quality, production readiness or full-system acceptance.
