# SmartPark AI — AI Engineering Project

> SmartPark AI is a computer-vision project for parking-bay occupancy detection, vehicle tracking and basic parking guidance in a miniature parking layout.

This repository contains the group evidence for Parts A and B, my individual Part C project scope, and the engineering artefacts through Week 7, including a tested offline vehicle-detection service.

**GO for offline development and replay. HOLD for driver guidance.** All 285 records passed the applicable Week 4 checks. The provisional V2 detector matched 26 of 51 labelled cars (F1 0.505). Missed cars make an empty detection unsafe as evidence of vacancy.

## Assessment guide

| Week | Notebook or document | Colab | Evidence |
|---|---|---|---|
| 1 | [Observations](docs/week1_observation_sheet.md) | — | [System map](docs/week1_system_map.png) · [Scope](docs/week1_project_scope.md) |
| 2 | [Requirements](docs/week2_requirements.md) | — | [Architecture](docs/week2_architecture_decisions.md) · [Acceptance tests](docs/week2_evaluation_criteria.md) |
| 3 | [Pipeline](notebooks/week3_pipeline.ipynb) | [Open](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/602e96a5986f58c278588339512adf6f5a38aafb/notebooks/week3_pipeline.ipynb) | [285 references](data/week3_manifest.json) |
| 4 | [Data quality](notebooks/week4_quality.ipynb) | [Open](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/602e96a5986f58c278588339512adf6f5a38aafb/notebooks/week4_quality.ipynb) | [Quality report](docs/week4_data_quality_report.md) · [Warning review](docs/week4_warning_review.csv) |
| 5 | [Model selection](notebooks/week5_model_selection.ipynb) | [Open](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/602e96a5986f58c278588339512adf6f5a38aafb/notebooks/week5_model_selection.ipynb) | [Decision PDF](docs/week5_model_selection_decision_record.pdf) · [20 CPU scores](evaluation/week5_evaluation_results.csv) |
| 6 | [AI integration](notebooks/week6_ai_integration.ipynb) | [Open](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/602e96a5986f58c278588339512adf6f5a38aafb/notebooks/week6_ai_integration.ipynb) | [Report PDF](docs/week6_integration_report.pdf) · [18 cases](evaluation/week6_integration_results.csv) |
| 7 | [Review workflow](notebooks/week7_ai_enhancement.ipynb) | [Open in Colab](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/0d4d04e0bf6b8b58a3fae1cbd864f5d6cef08c07/notebooks/week7_ai_enhancement.ipynb) | [V2 report](docs/week7_v2_report.md) / [PDF](docs/week7_v2_report.pdf) / [18 cases](evaluation/week7_v2_results.csv) |

Weeks 3 through 7 include saved local outputs. Pandera 0.26.1 validated 285 records. The two CPU detectors and the service ran locally. RT-DETR inference ran separately in Colab on a Tesla T4 and scoring used the private labels locally.

## Verify without the private archive

From the repository root, use Python 3.12. The first command only needs the standard library. The test suite also checks synthetic inputs and notebook structure.

~~~bash
python -m scripts.verify_public_evidence
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
~~~

Only use an approved environment for private replays. Keep the archive, any joined labels and raw predictions outside Git. Earlier commits may contain more detailed metadata. See the [publication rules](docs/public_evidence.md).

## Weekly Progress

| Week | Focus | Deliverable | Status |
|------|-------|-------------|--------|
| W1 | Project framing and system map | Part A observation evidence, Part B system map and individual Part C project scope | Reflection deferred |
| W2 | Requirements, evaluation and V1 architecture | Requirements specification, evaluation criteria, architecture diagram, ADR and traceability | Complete |
| W3 | FYP data inventory, preparation and V1 pipeline | Executed notebook, inventory, decisions, diagram and verified data hand-off | 285 records prepared |
| W4 | FYP data quality and responsible data practices | Pandera notebook, cleaned exports, validation evidence and quality report | GO for offline development and replay |
| W5 | Model selection | Compared both HOG classifiers and RT-DETR | Provisional SVM |
| W6 | AI integration | Controlled detection service, regression tests and integration report | V2 offline only |
| W7 | Manual review | [Version bundle](config/week7_bundle.json) and [focused checks](evaluation/week7_enhancement_checks.csv) | Offline review only |

## Week 7 replay

SmartPark follows the non-LLM option (Path B, Topic 7 slide 23). The [five-page report](docs/week7_v2_report.pdf) maps the five review actions to all 18 evaluation cases on page 4. Page 5 explains how to reproduce the checks. The detector matched 26 of 51 cars, so all routes keep occupancy unknown and guidance disabled.

From the project root with the development dependencies installed, run `python -m unittest discover -s tests -p test_week7.py -v` to check the public evidence and review logic. These tests do not require the private archive.

V2 highlights regions for a reviewer, distinguishes unscannable crops from empty results and always leaves occupancy unknown. All ten V1 detector outputs matched. Driver guidance remains disabled.

[Open Week 7 in Colab](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/0d4d04e0bf6b8b58a3fae1cbd864f5d6cef08c07/notebooks/week7_ai_enhancement.ipynb) and choose **Runtime > Run all**. Select a case in section 3 and rerun that cell. Try E09 and E10 to compare two different empty results. Colab uses the public evidence embedded in the notebook and needs no private files or GPU. See the [architecture](docs/week7_architecture.png), [measured comparison](docs/week7_performance.png) and [map verification](evaluation/week7_map_checks.json).

**Local replay.** To run it locally, use Python 3.12 with requirements-dev.txt from the repository root. With no private archive it reads published evidence. For an authorised full run, set SMARTPARK_FYP_INPUT_ZIP outside Git and run `python -m scripts.week7_evaluation` or execute the notebook. The notebook also runs the private map verification, available separately with python -m scripts.week7_review_demo. Fresh evaluation results go to runs/week7. Keep any real inspection maps private.

## Problem Statement

Drivers in busy parking facilities may spend time searching for available parking spaces, while parking operators need an efficient way to monitor occupancy. Computer vision can analyse camera images to identify occupied and vacant bays and track vehicles through a parking layout. This project will investigate these capabilities in a controlled miniature parking prototype, not a live shopping-centre deployment.

## Evidence of the Problem

- Lin, Rivano and Le Mouël review smart-parking functions, technologies and open challenges that aim to help drivers find suitable spaces. Source: *A Survey of Smart Parking Solutions* (2017). https://doi.org/10.1109/TITS.2017.2685143
- The PKLot study presents a labelled parking-lot image dataset for vacant/occupied-space classification and discusses the challenge of generalising across parking lots. Source: de Almeida et al. (2015), *PKLot—A Robust Dataset for Parking Lot Classification*. https://doi.org/10.1016/j.eswa.2015.02.009

## Initial Related Work / Existing Approaches

- **PKLot parking occupancy dataset and classification study** — [paper](https://doi.org/10.1016/j.eswa.2015.02.009), [dataset information](https://web.inf.ufpr.br/vri/databases/parking-lot-database/). **Limitation:** it supports occupancy-classification research but does not itself provide an integrated vehicle-tracking and parking-guidance application.
- **CNRPark / CNRPark+EXT** — [official dataset documentation](https://cnrpark.it/). **Limitation:** it focuses on visual occupancy classification; application-specific tracking and destination-based guidance require additional components.
- **Ultralytics YOLO object-detection framework** — [documentation](https://docs.ultralytics.com/). **Limitation:** detecting objects does not by itself implement parking-bay occupancy logic, persistent vehicle tracking or user guidance.

## Engineering Gap / Limitation

The project will investigate how to integrate parking-bay occupancy detection, vehicle tracking and basic guidance in one workflow. The prototype will be evaluated in a miniature environment, and its results will not be presented as proof of readiness for a real car park.

## Project Objectives

- **O1:** To design and develop a computer-vision prototype that detects occupied and vacant parking bays in a miniature parking layout.
- **O2:** To implement vehicle tracking and simple guidance towards an available parking bay.
- **O3:** To evaluate the prototype using detection accuracy and tracking/guidance performance.

## Target Users

Drivers or visitors who need to find an available parking space, and parking operators who need to monitor parking-bay occupancy.

## Data Sources

- **PKLot parking-lot database** — https://web.inf.ufpr.br/vri/databases/parking-lot-database/
- **CNRPark / CNRPark+EXT dataset** — https://cnrpark.it/
- **Project-collected footage:** images and video from the miniature parking prototype, with manually labelled bay occupancy and vehicle positions.

**Public technical documents used to inform the design:**
- Lin, Rivano and Le Mouël (2017), *A Survey of Smart Parking Solutions* — public PDF: https://perso.citi.insa-lyon.fr/flemouel/Research/Publications/Journals/2017/TITS2017.pdf
- de Almeida et al. (2015), *PKLot—A Robust Dataset for Parking Lot Classification* — public PDF: https://www.inf.ufpr.br/lesoliveira/download/ESWA2015.pdf
- Amato et al. (2017), *Deep Learning for Decentralized Parking Lot Occupancy Detection* — public preprint PDF: https://openportal.isti.cnr.it/data/2017/366883/2017_366883.preprint.pdf

The image datasets are intended for computer-vision experiments. The papers are background documents for reviewing the engineering context and evaluation approaches; they are not claimed to be training data for the vision model. Check dataset licences and access terms before use.

## Responsible AI Risks

- **Incorrect occupancy detection:** a vacant bay may be reported as occupied, or an occupied bay as vacant, leading to unreliable guidance.
- **Tracking errors:** a vehicle may be associated with the wrong position or parking bay.
- **Privacy:** camera footage may capture unnecessary visual information. Minimise collection and use controlled miniature scenes where possible.

## Proposed Evaluation

Prepare a labelled set of parking images or video frames. Evaluate occupancy-detection accuracy, vehicle-tracking consistency, guidance correctness and response time. Report the testing conditions and limitations.

## Week 1 — Project Framing and System Map

- [Part A observation sheet](docs/week1_observation_sheet.md)
- [Part A evidence folder](docs/evidence/)
- [Part B system map (PNG)](docs/week1_system_map.png)
- [Part B editable system map (Draw.io)](docs/week1_system_map.drawio)
- [Part B system map notes and reflection](docs/week1_system_map_notes.md)
- [Part C individual project scope](docs/week1_project_scope.md)

## Week 2 — Requirements, Evaluation and Architecture

- [Project framing, application scope and requirements specification (Sections 0–4)](docs/week2_requirements.md)
- [Evaluation criteria and reflection](docs/week2_evaluation_criteria.md)
- [V1 architecture, architecture decisions, trade-offs and requirements traceability](docs/week2_architecture_decisions.md)
- [V1 architecture diagram (PNG)](docs/week2_architecture_v1.png)
- [Editable V1 architecture source (Draw.io)](docs/week2_architecture.drawio)

The Week 2 documents connect the project objectives to functional, non-functional and Responsible AI requirements; define measurable evaluation criteria; and explain the conceptual architecture, supporting components, architecture decisions, accepted trade-offs and traceability to later evidence.

## Week 3 — Data Preparation and V1 Pipeline

The Computer Vision pathway prepares actual FYP miniature-parking data. It verified the image fingerprints and retained original JPEG geometry and time alignment for **85 detector-pilot images and 200 replay frames**. Repeating the pipeline reproduced all 285 ordered references.

- [Executed pipeline notebook](notebooks/week3_pipeline.ipynb) · [Open in Colab](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/602e96a5986f58c278588339512adf6f5a38aafb/notebooks/week3_pipeline.ipynb)
- [Data inventory](docs/week3_data_inventory.md) and [pipeline decisions](docs/week3_pipeline_decisions.md)
- [Pipeline diagram](docs/week3_pipeline_diagram.png) and [editable Draw.io source](docs/week3_pipeline_diagram.drawio)
- [Part B index](data/processed/image_manifest.csv), [Part C run output](data/pipeline_v1/images/image_manifest.csv), [lineage manifest](data/week3_manifest.json) and [V1 pipeline run manifest](data/pipeline_v1/images/pipeline_manifest.json)

## Week 4 — Data Quality and Responsible Data Practices

The FYP review passed all seven applicable validation rules. The public JSONL and pickle both reloaded with **285 matching references**. The public indexes omit individual box counts, car coordinates, bay states and tracks. Authorised code resolves labels in memory from the private archive. The decision is **GO for offline prototype development and replay**. Formal accuracy and safety evaluation requires independent labels and new held-out recordings.

- [Executed Pandera quality notebook](notebooks/week4_quality.ipynb) · [Open in Colab](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/602e96a5986f58c278588339512adf6f5a38aafb/notebooks/week4_quality.ipynb)
- [Data quality and governance report](docs/week4_data_quality_report.md)
- [Validation rules](docs/week4_validation_summary.csv), [validation failures](docs/week4_validation_failures.csv), [duplicate review](docs/week4_duplicate_review.csv) and [coverage chart](docs/week4_coverage_by_source.png)
- [Cleaned JSONL](data/prepared_chunks_clean.jsonl), [cleaned pickle](data/chunks_clean.pkl) and [review summary](docs/week4_fyp_review_summary.json)

### Rerun the notebooks

Install requirements-dev.txt with Python 3.12 for local notebook work. Run Week 3 and Week 4 with local Python or an approved Colab runtime. Both notebooks validate the original private records before writing public references. Check [the export rules](docs/public_evidence.md) before publishing new results.

Use the approved private **smartpark_fyp_review_input.zip** containing the project images and source mapping. Set **SMARTPARK_FYP_INPUT_ZIP** to its path or choose it in the notebook's Colab prompt. The image references in the prepared and cleaned metadata are relative to that ZIP. Load pickle files only from sources you trust.

For subsequent development use the reviewed FYP development records and the matching private image archive. Refer to the scope and limitations in the Week 4 report.

## Current Project Status

The [Week 6 detector](#week-6--ai-integration) runs offline. It proposes vehicle locations. Bay occupancy, tracking and guidance still require independent evaluation.

## Week 5 — Model Selection (Topic 5)

**Decision: PROVISIONAL — HOG + Linear SVM is the preferred development baseline; final model/system acceptance remains HOLD.** Two trained local HOG classifiers were tested on the same 10 crops: HOG-SVM achieved precision/recall/F1 of **0.490/0.490/0.490**; HOG-Random Forest achieved **1.000/0.412/0.583**. SVM was faster (median 86.95 ms/crop versus 671.93 ms/crop), while Random Forest had higher precision/F1 but missed more labelled cars. Both completed 10/10 with zero execution errors.

The labels are model-assisted, visually reviewed pilot annotations, not independent ground truth. The ten crops are derived from five source frames across D01/D05. These are vehicle-detection results, not parking-bay occupancy macro-F1 or tracking results.

- [Model Selection Decision Record v1.6](docs/week5_model_selection_decision_record.md) · [PDF](docs/week5_model_selection_decision_record.pdf)
- [10-item evaluation specification with private label references](evaluation/week5_private_eval.json)
- [Source lineage / SHA-256 evidence](evaluation/week5_source_lineage.json)
- [Per-item scores and prediction fingerprints](evaluation/week5_evaluation_results.csv) · [Original totals](evaluation/week5_evaluation_summary.json) · [Verification replay of the same items](evaluation/week5_verification.json)
- [HOG-SVM / Random Forest runner](scripts/week5_model_selection.py)
- [RT-DETR verified results and GPU replay](notebooks/week5_rtdetr_t4.ipynb) · [Open on T4](https://colab.research.google.com/github/lejun10290000/AI-Engineering--SmartPark-AI/blob/labs-1-6-review/notebooks/week5_rtdetr_t4.ipynb)
- [RT-DETR T4 results](evaluation/week5_rtdetr_results.csv) and [summary](evaluation/week5_rtdetr_summary.json) — 10/10 scored, 0/51 matches, F1 0.000 and undefined precision at confidence 0.25. Median GPU latency was 67.76 ms. The CPU timings are hardware-specific.
- [Colab/local notebook](notebooks/week5_model_selection.ipynb) and [reproduction guide](notebooks/week5_model_selection.md)
- [RT-DETR evaluation and access log](docs/week5_access_attempt.md)
- [Supporting evidence and run configuration](docs/week5_supporting_evidence.md)

The private archive and raw images are not committed. Full TCO, target-laptop latency, independent occupancy labels, tracking, false-vacant checks, reliability and privacy-retention tests remain outstanding.

## Week 6 — AI integration

- [Executed Week 6 notebook](notebooks/week6_ai_integration.ipynb) · [Supplementary empty-board checks](evaluation/week6_supplementary_controls.csv)

**Provisional V2 for offline vehicle proposals only.** HOG-SVM retains the highest recall after the T4 comparison. A 3 × 3 Gaussian filter before the Week 5 HOG-SVM matched 26 of 51 pilot boxes. The integrated service reproduced all ten Part A outputs and passed eight guardrail cases. E08 gained a false alarm. E09 is shorter than the HOG window. Guidance stays disabled pending independent occupancy, tracking, latency, reliability and privacy evaluation.

- [Integration report](docs/week6_integration_report.md) · [PDF](docs/week6_integration_report.pdf)
- [Selected configuration](config/promotion_v1.json) · [Three variants](config/integration_configs_v1.json) · [Version bundle](config/integration_bundle_v1.json)
- [Service](src/ai_service.py) · [Runner](scripts/week6_integration.py) · [Input policy](config/input_policy_v1.json) · [Schema](config/boxes_v1.schema.json) · [Controls](config/output_controls_v1.json)
- [30 comparisons](evaluation/week6_configuration_comparison.csv) · [Security cases](config/security_cases_v1.json) · [Security results](evaluation/week6_security_tests.csv) · [Contract tests](evaluation/week6_contract_tests.csv) · [18 regression cases](evaluation/week6_integration_results.csv)

**Next Showcase milestone.** Add an overlay that keeps uncertain bays labelled unknown. Collect independent labels from new recording sessions and check occupancy on at least 100 held-out frames. See the [acceptance criteria and remaining work](docs/week6_integration_report.md#9-next-steps).

### Local demonstration and replay

Use a trusted checkout, Python 3.12 and a fresh virtual environment. Set SMARTPARK_FYP_INPUT_ZIP to the approved archive outside the repository. On Windows PowerShell, run the following from the repository root after setting that variable.

```powershell
python -m pip install -r requirements-week6.txt
python -m scripts.week6_integration --smoke
```

The smoke check prints the allowed empty-board result, refusal of an empty request and total detector calls. Run `python -m scripts.week6_integration` to repeat the comparison and checks. New CSVs go to runs/week6 by default. Set SMARTPARK_RUN_DIR to use another destination. Measured times will vary. Preserve the published bundle as a record of the original run. Review any changed scores before promoting another version.

Week 5 now shares its fitting, detection and scoring functions with the service and uses a portable CPU lookup. Both classifiers reproduced the original per-crop counts. The original aggregate metrics and latencies are preserved. The public CSVs omit per-case box counts. The Week 5 fingerprints were computed during verification. The [bundle](config/integration_bundle_v1.json) distinguishes original measurements from the verification environment. The service uses approved local data and never downloads weights. The private archive and raw outputs must remain outside Git.

Run `python -m scripts.verify_public_evidence` from the repository root to check the published references, score coverage and bundle hashes without access to the private archive. Use Python 3.12.

## Next checks

1. Collect independent occupancy and tracking labels for held-out sessions.
2. Investigate confidence and class filtering on independent development scenes before reconsidering RT-DETR.
3. Review the E08 false alarm and run the [Week 2 acceptance tests](docs/week2_evaluation_criteria.md). Preserve unknown states and keep guidance disabled.
