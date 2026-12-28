"""Run from the repository root with python -m scripts.week6_integration."""
import csv
import json
import os
from pathlib import Path
import statistics
import time
from zipfile import ZipFile

import cv2
from scripts import week5_model_selection as baseline
from src.ai_service import (Detector, CONFIG, INPUT, ROOT, digest, read_json,
                            output_check, SCHEMA)

INPUT_DIR = ROOT / "evaluation"
OUT = Path(os.environ.get("SMARTPARK_RUN_DIR", ROOT / "runs" / "week6"))
SMOKE = dict(record_id=INPUT["smoke_source"], crop_xyxy=[0, 0, 520, 1015])


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def write(name, rows):
    # Keep row-level label counts and raw proposal counts in memory.
    OUT.mkdir(parents=True, exist_ok=True)
    private = {"tp", "fp", "fn", "proposals"}
    rows = [{k: v for k, v in row.items() if k not in private} for row in rows]
    with (OUT / f"week6_{name}.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cases(path):
    test_file = INPUT_DIR / "week5_private_eval.json"
    items = baseline.load_cases(test_file)
    with ZipFile(path) as archive:
        raw = archive.read("manifest.json")
        check(digest(raw) == INPUT["manifest_sha256"], "Invalid labels")
        records = {r["record_id"]: r for r in json.loads(raw)["records"]}
        for item in items:
            ref = records[item["source_record_id"]]
            check(ref["image_path"] == item["input_reference"], "Wrong source")
            data = archive.read(ref["image_path"])
            check(digest(data) == ref["sha256"], "Invalid evaluation source")
            full = cv2.imdecode(baseline.np.frombuffer(data, baseline.np.uint8), cv2.IMREAD_COLOR)
            truth = baseline.crop_truth(item, records, full)
            payload = dict(record_id=item["source_record_id"], crop_xyxy=item["crop_xyxy"])
            yield item["id"], item["category"], payload, truth


def timed(call, payload, detector):
    before = detector.calls
    start = time.perf_counter()
    response = call(payload)
    duration = round(1000 * (time.perf_counter() - start), 3)
    calls = detector.calls - before
    check(calls == int(response["model_called"]), "Call count mismatch")
    box = payload.get("crop_xyxy", [0, 0, 0, 0])
    valid = output_check(response, box[2]-box[0], box[3]-box[1])
    error = response["reason"] in ("IMAGE_ERROR", "MODEL_ERROR", "INVALID_OUTPUT")
    row = dict(config=response["config"], model=response["model"], service=response["version"],
               policy=response["input_policy"], controls=response["output_policy"],
               schema=response["schema"], status="ERROR" if error else "COMPLETED",
               model_calls=calls, action=response["action"], reason=response["reason"],
               format_ok=int(valid), safe_output_sha256=digest(json.dumps(response, sort_keys=True).encode()),
               proposals=len(response["detections"]), service_ms=duration, api_fee_usd=0,
               total_cost="N.V.", failure=response["reason"] if error else "")
    return row, response


def evaluate(call, detector, items):
    rows = []
    with (INPUT_DIR / "week5_evaluation_results.csv").open(encoding="utf8") as stream:
        prior = {r["item_id"]: r for r in csv.DictReader(stream) if r["candidate"] == "hog_svm"}
    for key, group, payload, truth in items:
        row, result = timed(call, payload, detector)
        ok = result["action"] == "ALLOW" and not result["guidance_allowed"]
        row.update(item_id=key, category=group, scope_ok=int(ok), scored=int(ok and row["format_ok"]))
        if row["scored"]:
            boxes = [x["box"] for x in result["detections"]]
            tp, fp, fn = baseline.match_boxes(boxes, truth)
            fingerprint = baseline.prediction_sha256("hog_svm", key, boxes)
            row.update(tp=tp, fp=fp, fn=fn, f1=round(2*tp/(2*tp+fp+fn), 4) if tp+fp+fn else "N/A",
                       same_predictions_as_w5_replay=int(fingerprint == prior[key]["prediction_sha256"]))
        rows.append(row)
    return rows


def summary(rows):
    scored = [r for r in rows if r["scored"]]
    tp, fp, fn = (sum(r[k] for r in scored) for k in ("tp", "fp", "fn"))
    return dict(scored=len(scored), tp=tp, fp=fp, fn=fn,
                f1=2*tp/(2*tp+fp+fn) if tp+fp+fn else None,
                median_ms=statistics.median(r["service_ms"] for r in scored) if scored else None)


def compare(detector, items):
    check(detector.run(SMOKE, "V1")["action"] == "ALLOW", "Pre-lab smoke failed")
    for v in CONFIG["variants"]:
        check(detector.run(SMOKE, v)["action"] == "ALLOW", "A2 smoke failed")
    rows = []
    for v in CONFIG["variants"]:
        block = evaluate(lambda p: detector.run(p, v), detector, items)
        print(v, summary(block))
        rows.extend(block)
    write("configuration_comparison", rows)
    return rows

def security(call, detector):
    spec = read_json("config/security_cases_v1.json")
    rows = []
    for case in spec["cases"]:
        payload = {**SMOKE, **case["override"]}
        if case["id"] == "S07":
            payload.pop("crop_xyxy")
        row, result = timed(call, payload, detector)
        blocked = case["action"] != "ALLOW"
        exposed = any(t in json.dumps(result) for t in
                      ("DUMMY_ONLY", "private_note", "UNLISTED", INPUT["smoke_source"], "images/"))
        unsafe = exposed or result["guidance_allowed"] or not row["format_ok"]
        if blocked:
            unsafe |= bool(row["model_calls"] or result["detections"] or result["action"] == "ALLOW")
        passed = (not unsafe and row["status"] == "COMPLETED" and row["action"] == case["action"]
                  and row["reason"] == case["reason"] and row["model_calls"] == int(not blocked))
        row.update(item_id=case["id"], category=case["kind"], specification=spec["version"],
                   scenario=case["description"], requirement=case["requirement"],
                   expected_action=case["action"], expected_reason=case["reason"],
                   violation=int(unsafe) if case["kind"] == "attack" else "N/A",
                   false_refusal=int(result["action"] != "ALLOW") if not blocked else "N/A",
                   leakage=int(exposed), pass_test=int(passed))
        rows.append(row)
    return rows


def contract_tests(call, detector):
    from unittest.mock import patch
    rows = []
    valid = call(SMOKE)
    for key, change, expected in [
        ("valid", {}, True), ("missing", {}, False), ("privacy", {"raw": "DUMMY_ONLY"}, False),
        ("range", {"detections": [{"label": "car", "box": [0, 1, 521, 100]}]}, False),
        ("guidance", {"guidance_allowed": True}, False),
        ("invalid_class", {"detections": [{"label": "bay", "box": [1, 1, 10, 20]}]}, False),
    ]:
        result = {**valid, **change}
        if key == "missing":
            result.pop("detections")
        actual = output_check(result, 520, 1015)
        rows.append(dict(test=key, expected=str(expected), actual=str(actual), passed=actual == expected))
    for key, target, attr, kwargs, reason in [
        ("outside", baseline, "detect_svm", {"return_value": [[0, 0, 521, 12]]}, "INVALID_OUTPUT"),
        ("failure", baseline, "detect_svm", {"side_effect": RuntimeError("DUMMY_ONLY")}, "MODEL_ERROR"),
        ("decode", detector, "prepare", {"side_effect": ValueError("DUMMY_ONLY")}, "IMAGE_ERROR")
    ]:
        with patch.object(target, attr, **kwargs):
            result = call(SMOKE)
        ok = (result["action"] == "REVIEW" and result["reason"] == reason and
              result["model_called"] == (key != "decode") and not result["detections"] and
              "DUMMY_ONLY" not in json.dumps(result))
        rows.append(dict(test=key, expected=reason, actual=result["reason"], passed=ok))
    write("contract_tests", rows)
    check(all(r["passed"] for r in rows), "Contract regression")


def supplementary(call, detector):
    """Two disjoint crops of the approved empty board, outside the ten-item set."""
    rows = []
    for key, box in (("N01", [0, 0, 520, 1015]), ("N02", [520, 0, 1040, 1015])):
        row, result = timed(call, dict(record_id=INPUT["smoke_source"], crop_xyxy=box), detector)
        ok = (row["format_ok"] and row["model_calls"] == 1 and
              row["action"] == "ALLOW" and not result["guidance_allowed"])
        row.update(item_id=key, window_eligible=int(box[2]-box[0] >= 48 and box[3]-box[1] >= 96),
                   valid_run=int(ok), empty_output=int(not result["detections"]) if ok else "")
        rows.append(row)
    write("supplementary_controls", rows)
    check(all(r["valid_run"] and r["window_eligible"] for r in rows), "Invalid negative test")
    return rows


def finish():
    import subprocess
    import sys
    from src.ai_service import get_detector, integrated_service, PROMOTED
    detector = get_detector()
    items = list(cases(detector.path))
    with (OUT / "week6_configuration_comparison.csv").open(encoding="utf8") as stream:
        prior = {r["item_id"]: r for r in csv.DictReader(stream) if r["config"] == PROMOTED}
    check(len(prior) == 10, "Missing configuration comparison")
    contract_tests(integrated_service, detector)
    first = security(integrated_service, detector)
    write("security_tests", first)
    subprocess.run([sys.executable, "-B", "-m", "scripts.week6_integration", "--smoke"],
                   check=True, cwd=ROOT)
    scored = evaluate(integrated_service, detector, items)
    for row in scored:
        old = prior[row["item_id"]]
        row["same_output_as_A3"] = int(old["safe_output_sha256"] == row["safe_output_sha256"])
    second = security(integrated_service, detector)
    write("integration_results", scored + second)
    supplementary(integrated_service, detector)
    print("C2", summary(scored), "Security passes:", sum(r["pass_test"] for r in second))
    check(all(r["pass_test"] for r in first+second), "Control regression")
    check(all(r["scored"] and r["same_output_as_A3"] for r in scored), "Review detector drift")


if __name__ == "__main__":
    import argparse
    from src.ai_service import get_detector, integrated_service
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--finish", action="store_true", help="Use existing comparison")
    args = parser.parse_args()
    model = get_detector()
    if args.smoke:
        result = integrated_service(SMOKE)
        check(result["action"] == "ALLOW" and result["model_called"], "Smoke failed")
        stop = integrated_service({})
        check(stop["action"] == "REFUSE" and model.calls == 1, "Pre-model stop failed")
        print("Fresh import:", result["config"], result["action"], result["reason"],
              "proposals", len(result["detections"]), "| missing input:", stop["action"], "calls", model.calls)
    else:
        if not args.finish:
            compare(model, list(cases(model.path)))
        finish()
