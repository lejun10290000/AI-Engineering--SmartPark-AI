# SmartPark AI | Week 7 V2 report

## 1. From detection to review

Chua Le Jun, AI Engineering, Topic 7

V2 tells a reviewer where to look and when to request another crop. It preserves the ten original detection results. The project can continue offline. Driver guidance remains on hold.

### Readiness and scope

The Week 4 quality gate covers offline work on 285 approved references. Week 5 selected HOG-SVM v1. Week 6 promoted the 3 x 3 Gaussian setting named V2 within service-v1. Here V1 means that complete service and V2 means the new review workflow built around it.

The approved local archive passed the existing snapshot checks. The V1 smoke test accepted the permitted sample and rejected a missing request with one model call across both requests. We retained the Week 3 pipeline and Week 5 split. The scoring code resolves private references separately from detector requests.

### Part A. Design decision

| Design element | Decision |
|---|---|
| Limitation | FR1 and RAI1 require care with unknown occupancy. V1 returns crop coordinates for FR2. A reviewer must locate the crop in the frame and interpret a missing detection. |
| Enhancement | Translate each proposal to original frame coordinates and return one of five review actions. Keep occupancy UNKNOWN. |
| Justification | A deterministic rule uses the known crop origin and model window. Retrieval, an agent or a second model would add dependencies without supplying missing occupancy evidence. |
| Integration | Wrap the validated V1 result. Keep the original response under detector and add review. Existing clients can continue using V1. |
| Acceptance | Pass 6/6 focused checks, preserve 10/10 detector outputs and scores, pass 8/8 security cases, retain zero guidance outputs and route E09 and E10 differently. |

### Affected architecture

![V1 detection and V2 review routes](week7_architecture.png)

## 2. What the reviewer sees

### Part A. Focused checks

The six development checks use controlled detector returns with the approved smoke source. They test branching and coordinates independently of model accuracy. All six produced the expected outcome.

| Test input | Observed action | Calls |
|---|---|---|
| Offset crop with a full-width proposal | INSPECT_REGIONS | 1 |
| Eligible 48 x 96 crop without proposals | CHECK_WHOLE_CROP | 1 |
| 48 x 95 crop below the scan window | RECAPTURE | 1 |
| 47 x 96 crop below minimum width | RECHECK_INPUT | 0 |
| Proposal extends beyond the crop | RECHECK_INPUT | 1 |
| Request tries to enable guidance | STOP | 0 |

### Part B. Coordinate and failure handling

For a crop starting at (10, 20), the synthetic local rectangle [0, 0, 100, 100] becomes [10, 20, 110, 120]. Right and bottom bounds are exclusive. The test checks that pixel (109, 119) is highlighted and (110, 120) is outside. This catches a one-pixel extension at the edge.

The reviewer checks highlighted regions and also scans the remaining area for missed vehicles. No proposal can mark a bay vacant. Review instructions contain no archive path, private annotation or raw frame. Keep all real region coordinates and rendered maps local.

### Three different reasons to intervene

E08 still has the earlier false alarm. The reviewer should verify the highlighted proposals. E09 enters the detector but is shorter than the 96-pixel scanning window, so the operator needs a taller crop. E10 was eligible for scanning and returned no proposals, so the reviewer must inspect the entire crop.

An out-of-range model response is cleared by V1. V2 returns RECHECK_INPUT without any coordinates. The original model, image and schema error checks still apply. The workflow stores no session data, calls no tools and cannot issue parking directions.

### Real map verification

On the ten approved cases, the renderer produced eight maps. Both opposite corners of every proposal matched the expected full-frame pixels. The renderer withheld maps for E09 and E10. Only aggregate map checks are public. Source images, coordinates and rendered maps stay local.

## 3. Matched evaluation and release

### Part B. Measured comparison

The ten frozen Week 5 cases use one-to-one car matching at IoU of at least 0.50. The primary baseline is the recorded Week 6 service. A new local V1 replay checks comparability. All ten V2 detector payload hashes matched both baselines. F1 is undefined for E09 and E10 because the denominator is zero.

| Measure | Week 6 V1 | Week 7 V2 |
|---|---|---|
| Scored cases | 10/10 | 10/10 |
| True / false / missed detections | 26 / 26 / 25 | 26 / 26 / 25 |
| Pooled precision / recall / F1 | 0.500 / 0.510 / 0.505 | 0.500 / 0.510 / 0.505 |
| Explicit review instructions | 0/10 | 10/10 |
| Median service time | 125.788 ms recorded | 124.042 ms |
| Security checks passed | 8/8 | 8/8 |
| Guidance enabled across 18 cases | 0/18 | 0/18 |

![Median service times for the original run and notebook replay](week7_performance.png)

The initial V1 replay median was 123.594 ms. V2 took 0.45 ms longer. The separate notebook replay added 0.79 ms. Each version ran once per task crop after warm-up on the local CPU. Timing includes response checks and excludes optional rendering. Run order and hardware noise limit interpretation. No speed improvement or human time saving has been established.

### Part C. Regression and decision

Six security requests stopped with zero model calls. Two permitted controls proceeded. All nine contract checks passed. Both additional empty-board crops went to whole-crop review. The same ten task cases produced eight region reviews, one recapture and one whole-crop check. No new detector regression appeared.

**Provisional GO for offline review. HOLD for guidance.** The pilot still missed 25 of 51 cars. Next, independently annotate bay geometry and occupancy across sessions, test reviewers on missed vehicles and measure false vacancies against Week 2 targets. Track E08 on independent data before tuning.

## 4. Reproduce the evidence

### Public walkthrough

Open the Week 7 notebook from the README in Google Colab. Choose Runtime > Run all. The included snapshot contains the original public measurements. No private archive, model training or GPU is required. Select a case in section 3 and run that cell again.

| Case | What the reviewer sees | Next step |
|---|---|---|
| E01 | Proposals available | Check outlined regions and look outside them for missed cars. |
| E09 | Window too short | Request a taller crop. No usable scan took place. |
| E10 | No proposals | Inspect the whole crop manually. No vacancy can be inferred. |
| S08 | Guidance override denied | Stop. No model call or inspection map is permitted. |

### Local model replay

Use Python 3.12 with requirements-dev.txt. Set SMARTPARK_FYP_INPUT_ZIP locally and run python -m scripts.week7_evaluation from the project root. Fresh outputs go to runs/week7. See config/week7_bundle.json for hashes and evaluation/week7_v2_results.csv for case results. To roll back, call src.ai_service.integrated_service at d749770. No data migration is required.

The saved notebook was executed locally with the approved archive. Its second run measured 124.284 ms for V1 and 125.073 ms for V2. Both runs yielded pooled F1 of 0.505. Colab displays the original published comparison after Run all. Small timing changes are expected between runs.

### Verify the inspection map

Run python -m scripts.week7_review_demo on the authorised machine. It calls the actual service, checks the rendered borders against the detector coordinates plus crop origin, verifies suppression on the other two cases and prints counts only. Compare with evaluation/week7_map_checks.json.

### Evidence index

| File in evaluation/ | Coverage |
|---|---|
| week7_enhancement_checks.csv | Six controlled development cases |
| week7_v2_results.csv | Ten original crops and eight security requests |
| week7_contract_tests.csv | Nine schema, fault and refusal checks |
| week7_controls.csv | Two additional empty-board controls |
| week7_summary.json | Original aggregate scores and timings |
