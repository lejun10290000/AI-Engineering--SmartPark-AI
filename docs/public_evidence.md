# SmartPark public evidence

The current release keeps the miniature images, box coordinates, bay histories and track positions in the approved local archive. Do not upload the archive or a joined dataset. Earlier commits contain restricted reference information. Limit repository access to authorised reviewers. For assessment, share a checked export of the current files without the .git directory. Do not distribute a clone or a Git bundle. For Colab, open the downloaded T4 notebook directly and run section B with the approved subset only.

| Stage | Public record | Verification |
|---|---|---|
| Week 3 | Two ordered indexes and the source and run manifests | Match 285 image hashes and compare both indexes byte for byte. |
| Week 4 | JSONL and pickle with six reference fields per row | Run all seven checks against the private inputs. Verify equality of both reference exports. |
| Week 5 | Ten case references, per-item F1, timing, prediction fingerprints and group totals | Resolve labels from the pinned private manifest only after verifying the source hashes. |
| Week 6 | Service version, outcome, scores, timing and output hashes | Compare the ten V1 predictions with the Week 5 replay and the saved service with the selected configuration. |

## Local replay

Set SMARTPARK_FYP_INPUT_ZIP to the private archive outside the repository. Use a fresh working copy for measurement. The original experiment and verification environments are recorded separately. Training and scoring read the labels locally. Application requests supply just a permitted record ID and crop.

The Week 6 CSVs preserve the original service timings. Their same_predictions_as_w5_replay field compares exact sorted boxes on the verification run. Equal TP, FP and FN counts alone do not imply equal coordinates. The CSVs contain no raw box list or per-case reference counts.

Use the JSONL for inspection. Only load pickle files produced by your own trusted run. For an authorised replay join the private records in memory by record_id after checking the private manifest, image SHA-256 and path. Keep unknown states intact and never treat detector silence as proof of vacancy.
