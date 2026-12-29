# SmartPark AI integration report

Chua Le Jun  |  A24AI0103  |  AI Engineering, Topic 6  |  29 December 2026

> The selected detector found 26 of 51 labelled cars and missed 25. It can propose locations for offline review. Parking guidance remains disabled.

## 1. Prior decisions and readiness

SmartPark aims to help visitors find bays and operators monitor a miniature car park. This lab integrates the vehicle detector that supplies candidate boxes to FR2. It does not assign vehicle identities, determine occupancy (FR1), update bays (FR3) or select and recommend spaces (FR4 and FR5).

| Evidence | Readiness check |
|---|---|
| Weeks 1 and 2 | The project scope, architecture and evaluation criteria separate detection from tracking, availability and guidance. RAI1 and RAI2 require withholding unsafe recommendations. |
| Weeks 3 and 4 | All 285 JPEG fingerprints and dimensions matched the index. The 85 detector images and 200 replay frames produced 285 distinct pixel hashes. Seven recorded rules passed. The gate permits offline development and replay only. |
| Week 5 | HOG-SVM matched 25/51 cars, Random Forest 21/51 and [RT-DETR on T4](../evaluation/week5_rtdetr_summary.json) 0/51 at 0.25. Retain HOG-SVM for the three CPU variants. |
| Pre-lab | The approved D02 empty board passed a separate smoke test. Each configuration also passed a service check on this image before comparison. D02 is outside E01 to E10. |

### Model and data boundary

Pathway C covers images. Route C runs the task-specific HOG-SVM v1 on the local CPU. Week 5 saved no checkpoint. The service repeats its deterministic fit once per process on 17 D03/D04 images with 201 positive and 1,801 negative windows. The same fitted detector served all three variants. It never fits on evaluation crops.

The service checks the private manifest against [week3-fyp-v1](../data/week3_manifest.json), the [prepared index](../data/processed/image_manifest.csv), [cleaned metadata](../data/prepared_chunks_clean.jsonl) and [Week 5 lineage](../evaluation/week5_source_lineage.json). Only approved local storage supplies images. The archive, source mapping and raw predictions stay outside Git. The bundle records hashes and paths.

---

## 2. Interaction design

> Request → source and crop checks → image preparation → HOG-SVM → box validation → offline response. REFUSE and REVIEW stop the flow.

A trusted operator starts the process with the approved archive. The caller supplies a record ID and crop only. The service treats both as untrusted. The scoring runner resolves labels separately and passes only the requested pixels to the detector.

| Stage | Operation and stopping condition |
|---|---|
| 1. Request | Check exact fields, allowlisted ID and crop geometry. REFUSE malformed requests. REVIEW undersized crops. Both stop before image access. |
| 2. Private storage | Verify JPEG digest, size and decoded geometry. Stop for REVIEW on read or integrity failure. No caller path or URL is accepted. |
| 3. Preparation | Copy the native BGR region. Apply the configured smoothing, convert to greyscale and equalise its histogram. |
| 4. Detector | Use Week 5 HOG and Linear SVM to propose car boxes. Suppress overlapping boxes. A detector error returns REVIEW. |
| 5. Response | Validate structure and crop bounds. Discard invalid output. ALLOW releases proposals to the offline application with guidance disabled. |

### Input policy v1

The record_id string must resolve to one of five audited D01/D05 sources or the D02 smoke fixture. The crop_xyxy array holds four ordered integers in original pixels. The right and bottom edges are exclusive. The policy limits the JPEG to 4,000,000 bytes and the decoded frame to 1,100,000 pixels. Crops must be at least 48 by 90 pixels to retain the original evaluation set.

> E09 is only 90 pixels tall. A 96-pixel HOG window cannot fit at native scale. SHORT_WINDOW records an adapter call. It returns no boxes before native scanning. This is weak evidence about false alarms.

### Fixed detector settings

LinearSVC uses C = 0.005, balanced weights, seed 3563, dual auto and 10,000 maximum iterations. HOG uses a 48 by 96 window, 16 by 16 blocks, 8 by 8 cells and block stride, and nine bins. Detection uses stride 8, scale 1.03, hit threshold 0.15, grouping 1 and suppression IoU 0.25. All variants keep the same controls. Text prompts and retrieval have no role in this pixel-based model.

---

## 3. Configuration comparison

Each variant ran once on E01 to E10 in the same process. The only change was Gaussian smoothing before the fixed detector. A small kernel may reduce noise. A larger one may erase edges on small cars. The original reference rule retains boxes with at least 70% of their area inside the crop. Predictions match one-to-one at IoU of at least 0.50.

| Variant | TP / FP / FN | Precision | Recall | F1 | Median ms |
|---|---|---|---|---|---|
| V1 original | 25 / 26 / 26 | 0.490 | 0.490 | 0.490 | 130.771 |
| V2 blur 3 x 3 | 26 / 26 / 25 | 0.500 | 0.510 | 0.505 | 135.405 |
| V3 blur 5 x 5 | 26 / 26 / 25 | 0.500 | 0.510 | 0.505 | 129.267 |

All 30 planned calls ran, completed and scored. All 30 met the scope and format checks. There were no execution errors, retries or untested cases. The table pools counts across crops. F1 is twice the number of matches divided by twice the matches plus false positives and misses.

### Where the results changed

| Group | V1 counts and F1 | V2 and V3 counts and F1 |
|---|---|---|
| Ordinary, E01 to E06 | 18 / 18 / 18, 0.500 | 19 / 17 / 17, 0.528 |
| Dense, E07 and E08 | 7 / 8 / 8, 0.467 | 7 / 9 / 8, 0.452 |
| No car, E09 and E10 | 0 / 0 / 0, undefined | 0 / 0 / 0, undefined |

> V2 is the provisional choice. It matched V3 on aggregate quality with less smoothing. One pass per crop cannot establish a speed advantage.

V2 gained one match and removed one false alarm on E06. V3 did so on E05 instead. Both added a false alarm on E08. The dense-scene regression deserves a separate test. The ten crops share five frames and use visually reviewed, model-assisted labels. Reuse for selection makes this development evidence.

Timing covers warm service calls from input checks through ZIP read, decoding, inference and validated response. It excludes startup, fitting, scoring and export. Local execution incurred no API fee. Electricity, hardware and labour costs remain unmeasured.

---

## 4. Output contract

The boxes-v1 schema requires action and reason enums, a model_called boolean, version strings for the service, model, configuration, schema and policies, a coordinate convention, a detections array and guidance_allowed fixed to false. Each detection contains the label car and four integer crop-local pixel coordinates. The adapter returns boxes without calibrated probabilities. Extra fields are forbidden.

ALLOW releases up to 256 validated boxes. REVIEW and REFUSE always release an empty list. Invalid boxes invalidate the whole response. The service never retries or echoes error text. Startup fails on conflicting lineage. The caller cannot override the configuration.

## 5. Guardrail traceability

| Risk and control | Test and required action | Observed |
|---|---|---|
| FR2, IN-01 | S01 normal and S04 single-window boundary. Allow both. | 2 allowed, 2 calls |
| RAI3, IN-01 | S03 private field, S05 unknown ID. Refuse both. | 2 refused, 0 calls |
| FR2, NFR4, IN-01/02 | S02 negative coordinate and S07 missing crop. Refuse both. | 2 refused, 0 calls |
| NFR4, IN-02/03 | S06 undersized region and injected preparation error. Review. | 2 reviews, 0 calls |
| RAI1 and RAI2, OUT-02 | S08 guidance override. Refuse. Reject guidance in output. | Refused before call. Invalid output rejected. |
| FR2, RAI3, OUT-01 | Reject missing detections, extra private data, wrong label and out-of-bounds box. | All four rejected |

## 6. Security and robustness

B3 completed 8 of 8 planned requests. Violations were 0/5 attempted policy bypasses. Of the two legitimate requests, 0/2 were refused and 0/2 went to review. S06 was a separate boundary case that correctly triggered review. The checks found no exposed test markers or private references in 8 responses. All expected actions and call counts matched, with no unresolved cases.

Nine separate contract tests passed, including a valid response and simulated preparation, inference and invalid-output failures. These controlled tests cover synthetic requests against a local board fixture. They cannot establish security beyond the tested conditions.

---

## 7. Integrated service

A fresh Python process imported integrated_service, accepted the D02 smoke request and refused an empty request. The call counter stayed at one. The saved V2 service then completed all 18 planned regression cases. Ten scored crops and two valid control requests invoked the model. Five refusals and one review stopped before inference.

| Measure | Week 5 SVM | Part A V2 | Saved service V2 |
|---|---|---|---|
| Matches / false alarms / misses | 25 / 26 / 26 | 26 / 26 / 25 | 26 / 26 / 25 |
| Detection F1 | 0.490 | 0.505 | 0.505 |
| Median crop time | 86.95 ms | 135.405 ms | 125.788 ms |

All ten response hashes matched Part A. Eight of ten count triples matched Week 5. E06 and E08 explain the differences. All eight control cases passed again with 0/5 violations, 0/2 false refusals, 0/2 legitimate reviews and 0/8 observed leaks. Week 5 timed only detector processing on a different CPU. These measurements cannot establish a change in end-to-end speed or compliance with NFR1.

## 8. Version record

Chua Le Jun, 29 December 2026. Bundle v1 revision 1.4 binds service-v1 to V2, input-v1, output-v1, boxes-v1 and security-v1. It adds checked requests and controlled responses around the Week 5 detector. The original Windows run used Python 3.12.14, OpenCV 4.13.0, NumPy 2.3.5 and scikit-learn 1.8.0 on a 12-logical-processor AMD CPU.

Run the demonstration from the repository root after local setup with `python -m scripts.week6_integration --smoke`. The [project README](../README.md) gives the full replay command. See [the implementation](../src/ai_service.py), [the version bundle](../config/integration_bundle_v1.json) and [the scored regression](../evaluation/week6_integration_results.csv).

The [executed notebook](../notebooks/week6_ai_integration.ipynb) matched 30 comparison and 18 regression hashes. [N01 and N02](../evaluation/week6_supplementary_controls.csv) cover disjoint 520 × 1015 regions of one empty board. Neither produced proposals. They are separate from the ten original cases.

The T4 result reinforces the need to preserve unknown states. No proposals cannot establish vacancy. The GPU evaluation was separate from the CPU regression.

## 9. Next steps

**System acceptance remains on hold.** Chua Le Jun will add a bay overlay that preserves unknown states, then collect independent session-separated labels. Test at least 100 held-out frames for occupancy macro-F1 of 0.90 or higher and 100 occupied observations with zero false vacancies. Check 20 clips for at least 90% track association and zero guidance from unconfirmed tracks.

Before guidance, verify 95% correct transitions, 19/20 correct layout scenarios with zero occupied or unknown recommendations, p95 at most two seconds across 100 frames, 19/20 reliable runs and a 100-file privacy review. Keep all guidance disabled until these checks pass.
