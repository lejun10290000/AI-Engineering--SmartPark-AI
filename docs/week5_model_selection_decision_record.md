# SmartPark AI — Model Selection Decision Record (MSDR)

**Version:** 0.2 (provisional draft)  
**Prepared:** 20 December 2026  
**Owner:** Chua Le Jun  
**Project:** SmartPark AI — Computer Vision-Based Parking Occupancy Detection and Vehicle Tracking  
**Decision status:** **PROVISIONAL — evaluation dataset and controlled runs still required**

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
| Build | Defer. | Training a detector from scratch is not justified by the small, project-specific pilot set and would require more independently labelled data and compute. |
| Buy / consume | Not selected for the current prototype. | The architecture does not require a hosted API. Local inference better fits the existing offline-development gate and avoids sending camera frames to a third-party endpoint. |
| Adopt | **Preferred path for Topic 5 comparison.** | Start with existing pretrained object detectors, unchanged weights, running locally. Compare eligible candidates on the same permitted private image set. |
| Adapt | Defer. | Fine-tuning is only justified after a repeatable detection gap is shown against a valid baseline and a governed training/validation split exists. No fine-tuning is required by this lab. |

The least complex defensible path is local adoption of an existing detector. The detector does not solve tracking or safe guidance by itself.

## 3. Candidate evidence and inventory

Candidates below are genuine object-detection models suitable for a documentary comparison. Candidate A and B have official model documentation and identified local inference routes. The exact checkpoint files, package/runtime versions, local resource availability and applicable model-use conditions must be recorded at execution time.

| Candidate | Exact model ID / checkpoint | Developer and task | Access path | Licence / use condition | Evidence and checked date | Test status |
|---|---|---|---|---|---|---|
| A | `yolo26n.pt` (YOLO26 nano detection) | Ultralytics; object detection, pretrained on COCO | Local inference through `ultralytics` Python package | AGPL-3.0 or Enterprise terms. For this public coursework repository, check that intended project/source distribution complies with AGPL-3.0; do not assume a proprietary deployment right. | Official YOLO26 docs: https://docs.ultralytics.com/models/yolo26 ; detection guide: https://docs.ultralytics.com/tasks/detect ; checked 20 Dec 2026. | Documentary candidate; execution pending. |
| B | `PekingU/rtdetr_r50vd` | Peking University; RT-DETR object detection | Local inference using Hugging Face Transformers | Model card identifies Apache-2.0. Verify dependencies and any dataset/weight notices before reuse. | Official model card: https://huggingface.co/PekingU/rtdetr_r50vd ; checked 20 Dec 2026. | Documentary candidate; execution pending. |
| C | `yolo11n.pt` (YOLO11 nano detection) | Ultralytics; object detection | Local inference through `ultralytics` Python package | AGPL-3.0 or Enterprise terms; same source-disclosure consideration as Candidate A. | Official YOLO11 docs: https://docs.ultralytics.com/models/yolo11 ; checked 20 Dec 2026. | Documentary candidate; execution pending. |

Candidate A and C are from the same vendor and package family, so their comparison is a model-version/scale comparison rather than an independent-provider comparison. Candidate B provides a different architecture/provider. All three are relevant to vehicle detection, but generic COCO pretraining does not prove good detection of miniature toy vehicles, roof markers or the project's camera view. Confirm that the COCO label mapping includes the intended vehicle class (e.g., car) and document any class mismatch.

### Seven engineering axes

| Axis | A — YOLO26n | B — RT-DETR R50vd | C — YOLO11n |
|---|---|---|---|
| Data privacy / provider handling | Local inference keeps frames on the chosen runtime; privacy still depends on storage/runtime controls. | Same: local inference; image handling remains the project owner's responsibility. | Same as A. |
| Lineage / transparency / licence | Official model docs and AGPL-3.0 / Enterprise licensing route identified. Verify exact checkpoint/revision and compliance. | Public model card and Apache-2.0 identifier; verify full model card, weights revision and dependencies. | Official model docs and AGPL-3.0 / Enterprise licensing route identified. Verify exact checkpoint/revision and compliance. |
| Performance evidence | Vendor reports family-level benchmarks on specified hardware; those are not comparable to this miniature dataset or the user's laptop. Measure locally. | Model card contains model/evaluation details; hardware/dataset differs from this task. Measure locally. | Vendor documentation provides model/benchmark information; not a substitute for this local test. |
| Functionality required by architecture | Detection boxes/classes/confidence; no complete parking logic or persistent application tracking. | Detection boxes/classes/scores; tracking and bay logic remain separate. | Detection boxes/classes/confidence; no complete parking logic or persistent application tracking. |
| Control / deployment flexibility | Local CPU/GPU and documented export routes; package/runtime choices affect reproducibility. | Local Transformers/PyTorch loading; more control over preprocessing and inference. | Local CPU/GPU and documented export routes. |
| Cost / TCO evidence | No hosted per-call fee in local inference; record compute device, runtime, setup and maintenance. Current local TCO is N.V. | Same local-cost accounting; model size and hardware use must be measured. TCO is N.V. | Same local-cost accounting; TCO is N.V. |
| Engineering / operational effort | Familiar integrated Ultralytics API; install, weights download, class mapping and local benchmark still required. | Transformers/PyTorch setup and preprocessing; likely more configuration than a single Ultralytics call. Measure setup and inference separately. | Familiar Ultralytics API; same operational family as A. |

**N.V.** means not verified. No vendor benchmark is used as a measured SmartPark score. Record exact package versions, checkpoint revision/hash, device, image size, precision, confidence threshold, preprocessing and date in the runner output.

## 4. Hard constraints and pre-evaluation filter

Hard constraints are derived from the existing project requirements and Topic 4 governance boundary. A measurement target is **Pending evaluation**, not a pre-evaluation pass.

| ID | Constraint | Evidence / threshold | Verification stage |
|---|---|---|---|
| H1 — RAI3 / Topic 4 gate | The input must be within the approved offline miniature-project scope and stay on an authorised local runtime; do not upload private footage to an unapproved hosted endpoint. | Topic 4 GO for offline development/replay; local execution path. | Before evaluation |
| H2 — FR1 / O1 | The candidate must perform image object detection and output vehicle-relevant boxes/classes/scores. | Official model docs/model card and valid checkpoint. | Before evaluation |
| H3 — licence / access | Model weights and code must be accessible under an identified applicable licence and terms acceptable for this public coursework repository. | Verify actual model/repo licence and dependencies. | Before evaluation |
| H4 — NFR2 | Occupancy quality threshold ≥0.90 macro-F1. | Requires downstream bay logic and independently labelled bay ground truth; pending. | During evaluation |
| H5 — NFR1 | p95 frame-to-result latency ≤2.0 seconds. | Measure on same local machine, same input size and timing boundary; pending. | During evaluation |
| S1 — NFR3 | Prefer higher tracking association accuracy (target ≥90%). | Evaluate separately with a fixed tracker and manually annotated clips. | During evaluation |
| S2 — engineering effort / TCO | Prefer lower setup and operational effort without violating the hard constraints. | Record installation, runtime, hardware and maintenance assumptions. | Before/during evaluation |

### Pre-evaluation outcome

| Candidate | H1: authorised local handling | H2: detection capability | H3: licence/access check | Outcome before testing | Reason / next action |
|---|---|---|---|---|---|
| A — YOLO26n | PASS for documented local route; confirm runtime is local | PASS, documented detection model | CONDITIONAL: AGPL-3.0/source-disclosure terms must be reviewed | **Eligible with licence condition** | Verify public-source compliance, exact checkpoint and local runtime before execution. |
| B — RT-DETR R50vd | PASS for documented local route; confirm runtime is local | PASS, model card identifies object detection | PASS provisionally: model card identifies Apache-2.0; verify dependencies and revision | **Eligible, subject to dependency check** | Verify model card/dependencies and install checkpoint locally. |
| C — YOLO11n | PASS for documented local route; confirm runtime is local | PASS, documented detection model | CONDITIONAL: AGPL-3.0/source-disclosure terms must be reviewed | **Eligible with licence condition** | Same licence review as A; verify exact checkpoint and local runtime. |

No candidate is marked as having passed performance thresholds before the mini evaluation. If the licence/access conditions cannot be verified, do not execute that candidate; record the actual blocker and seek a compliant alternative. The public repository's visibility alone does not establish licence compliance.

## 5. Private mini-evaluation specification

### Evaluation question

Among the eligible local pretrained detectors, which candidate provides the most useful vehicle detections on the authorised miniature-parking images under the same conditions, without exceeding the Topic 2 latency target?

### Dataset and ground-truth control

- Create `evaluation/week5_private_eval.json` with exactly 10 unique items.
- Use approved image references from an authorised capture split. Keep private image bytes and source mapping outside GitHub if they contain incidental people or restricted footage.
- Manually inspect and label the car bounding boxes in the selected 10 images before running either candidate. Record the annotation file/version and annotator/date. Do not use the existing prototype telemetry as independent ground truth.
- Include normal, small/distant, partial-occlusion, crowded/overlapping, empty/negative and challenging lighting/obstruction cases where available.
- Split by whole recording/session, not adjacent frames. If there is no independent held-out session, label the evaluation as practice-only and do not claim generalisation.
- Same static images, label mapping, image dimensions/preprocessing policy and scoring method for every candidate.
- Candidate outputs are boxes, class labels and confidence scores. Use IoU ≥ 0.50 and one-to-one matching to compute precision, recall and F1 for the vehicle class. The project's NFR2 macro-F1 applies to downstream occupied/vacant bay classification, not raw object detection; therefore report detector F1 separately and do not equate the two.
- Record latency per item on the same local machine, with model loading excluded and image preprocessing/inference/postprocessing boundary stated. Report median and p95 where meaningful; 10 items are too few for a robust latency-tail claim, so the formal NFR1 test still needs at least 100 frames.

### Coverage plan for the 10 items

| IDs | Category / difficulty | Required coverage |
|---|---|---|
| E01–E02 | Ordinary single-vehicle | Clearly visible toy car, different positions or orientations. |
| E03–E04 | Small / distant vehicle | Reduced apparent vehicle size or farther bay position. |
| E05–E06 | Occlusion / overlap | Partly hidden vehicle or close adjacent vehicles, if present in authorised footage. |
| E07 | Crowded scene | Several cars or overlapping boxes. |
| E08 | Empty / negative scene | No vehicle in the defined view; check false detections. |
| E09 | Lighting / reflection challenge | Brightness, shadow or reflection case from an authorised image. |
| E10 | Obstruction / uncertainty | Hand/object obstruction or visually ambiguous case; assess whether detection uncertainty is handled safely. |

The actual image paths, ground-truth boxes and source IDs must be filled from verified authorised files. The categories above are the intended coverage, not assertions that those exact examples already exist.

### Scoring rule

For each image, match predicted vehicle boxes to ground-truth vehicle boxes using IoU ≥ 0.50 with one-to-one matching. A matched pair is TP, an unmatched prediction FP, and an unmatched ground-truth box FN. Report aggregate precision, recall and F1 over all 10 images, plus per-category results. Empty/negative items contribute false positives but no ground-truth positives. Keep errors and missing runs explicit.

For parking-level acceptance, a separate manually labelled bay-state evaluation is still needed to calculate occupied/vacant macro-F1 and false-vacant events. The 10-item detector mini evaluation is selection evidence only and does not prove NFR2/RAI1 acceptance.

## 6. Controlled execution results

**Execution status: NOT YET RUN.** This section must be updated only with actual local outputs.

| Candidate | Planned items | Attempted | Completed | Scored | Errors | Detection precision / recall / F1 | Median latency | Cost / TCO |
|---|---:|---:|---:|---:|---:|---|---|---|
| A — YOLO26n | 10 | Not run | Not run | Not run | Not run | Not measured | Not measured | N.V. |
| B — RT-DETR R50vd | 10 | Not run | Not run | Not run | Not run | Not measured | Not measured | N.V. |
| C — YOLO11n | 10 | Not run | Not run | Not run | Not run | Not measured | Not measured | N.V. |

Record, per item and model: exact checkpoint/revision, execution status (OK/ERROR/Not Tested), actual output reference, TP/FP/FN, IoU matching result, latency, device, image size, confidence threshold, preprocessing, package versions and error details. Do not silently drop failures.

The 10-item evaluation is not adequate to claim the NFR1 p95 target; run the separate ≥100-frame measurement for that threshold. Tracking association requires a fixed tracking algorithm and independently annotated clips; do not attribute tracker performance to the detector model alone.

## 7. Result interpretation and acceptance

No post-evaluation acceptance decision can be made until the runs are completed. The candidate that meets the documented hard constraints and gives the best task-specific detection quality/latency/effort trade-off can be preferred for further prototype integration. If fewer than two eligible models can actually be tested after reasonable attempts, document the attempts, blocker, evidence and recovery plan, and keep the selection provisional. If mandatory governance or performance requirements fail or remain unresolved, use HOLD rather than approving a blocked access path.

The full user-facing SmartPark system is not accepted by selecting a detector. Occupancy logic, tracking, state updates, uncertainty checks, privacy controls and guidance must still be integrated and evaluated separately.

## 8. Adaptation / intervention decision

Adopt pretrained weights unchanged first. Do not build a detector from scratch or fine-tune merely because it is available. If the manual mini evaluation later shows a persistent, repeatable miniature-car detection gap, first inspect image scale, preprocessing, camera framing and annotation quality. Then compare a documented stronger/specialised detector. Fine-tuning/PEFT is deferred until an adequate independently labelled training set, session-separated validation set and baseline exist. No automatic RAG or LLM component is applicable to this computer-vision task.

## 9. Revisit / swap triggers

Revisit this decision when any of the following occurs:

1. Held-out detection or downstream occupancy performance fails the applicable Topic 2 target.
2. A model's p95 frame-to-result latency exceeds 2.0 seconds on the documented target setup.
3. Any false-vacant recommendation or guidance based on an incorrect/unconfirmed track is observed.
4. The Topic 4 data gate, privacy scope, footage permissions, model licence, checkpoint availability or provider terms change.
5. A new independently labelled recording session or materially stronger candidate becomes available.
6. Integration shows that detector outputs cannot support the existing bay-state and guidance architecture.

## 10. Decision version and evidence register

**MSDR version:** 0.2 (provisional draft)  
**Prepared:** 20 December 2026  
**Owner:** Chua Le Jun  
**Candidate versions:** record checkpoint revisions/hashes and runtime versions at execution.  
**Evidence:** repository Topics 2–4 files, Topic 3 manifests, Topic 4 report and the official candidate documentation linked above.  
**Reviewer:** Not recorded.

### Limitations

This draft selects a model family/path for evaluation, not a validated best model. The Topic 4 development data is not independent ground truth. Ten images offer only a small selection screen. The current work does not establish performance on real car parks, production reliability, full-system acceptance or real-world generalisation.
