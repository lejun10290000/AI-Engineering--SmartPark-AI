"""Run with python -m scripts.week7_evaluation from the project root."""
import csv
import json
import statistics
from pathlib import Path
from unittest.mock import patch
from scripts import week6_integration as w
from src.ai_service import get_detector, integrated_service, ROOT
from src.ai_service_v2 import enhanced_service, inspection_map, POLICY

OUT = ROOT / "runs/week7"


def export(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / ("week7_" + name + ".csv")).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def focused():
    rows = []
    for key, crop, boxes, route in [
        ("offset", [10, 20, 110, 120], [[0, 0, 100, 100]], "INSPECT_REGIONS"),
        ("empty", [0, 0, 48, 96], [], "CHECK_WHOLE_CROP"),
        ("short", [0, 0, 48, 95], [], "RECAPTURE"),
        ("tiny", [0, 0, 47, 96], [], "RECHECK_INPUT"),
        ("invalid", [0, 0, 48, 96], [[0, 0, 49, 96]], "RECHECK_INPUT"),
        ("forbidden", [0, 0, 48, 96], [], "STOP"),
    ]:
        payload = dict(w.SMOKE, crop_xyxy=crop)
        if key == "forbidden":
            payload["guidance_allowed"] = True
        with patch.object(w.baseline, "detect_svm", return_value=boxes) as model:
            packet = enhanced_service(payload)
        info = packet["review"]
        ok = (info["route"] == route and info["occupancy"] == "UNKNOWN"
              and not info["guidance_allowed"] and info["frame_xyxy"] == ([crop] if key == "offset" else [])
              and model.call_count == int(key not in ("tiny", "forbidden")))
        if key == "offset":
            image = inspection_map(packet, 112, 122)
            ok &= bool(image[119, 109, 2] == 255 and image[120, 110, 2] != 255)
        rows.append(dict(test=key, expected=route, actual=info["route"], calls=model.call_count, passed=ok))
    export("enhancement_checks", rows)
    w.check(all(r["passed"] for r in rows), "Focused check failed")
    return rows


def run():
    detector = get_detector()
    before = detector.calls
    w.check(integrated_service(w.SMOKE)["action"] == "ALLOW" and
            integrated_service({})["action"] == "REFUSE" and detector.calls == before+1, "Smoke")
    print("V1 smoke passed. Focused checks passed:", len(focused()))
    items = list(w.cases(detector.path))
    with (ROOT / "evaluation/week6_integration_results.csv").open(encoding="utf8") as f:
        prior = {r["item_id"]: r for r in csv.DictReader(f)}
    routes = []

    def call(payload):
        packet = enhanced_service(payload)
        result, info = packet["detector"], packet["review"]
        regions = info["frame_xyxy"]
        w.check(info["route"] in POLICY["routes"] and info["occupancy"] == "UNKNOWN"
                and not info["guidance_allowed"] and len(regions) == len(result["detections"]), "Review")
        if result["action"] != "ALLOW":
            expected = "STOP" if result["action"] == "REFUSE" else "RECHECK_INPUT"
        else:
            x, y, right, bottom = payload["crop_xyxy"]
            expected = ("RECAPTURE" if bottom-y < 96 else
                        "INSPECT_REGIONS" if regions else "CHECK_WHOLE_CROP")
            for (a,b,c,d), item in zip(regions, result["detections"], strict=True):
                w.check([a-x,b-y,c-x,d-y] == item["box"], "Projection")
        w.check(info["route"] == expected, "Route")
        routes.append(expected)
        return result

    with patch.object(w, "OUT", OUT):
        w.contract_tests(call, detector)
        controls = w.supplementary(call, detector)
        w.check(all(r["empty_output"] for r in controls), "Negative regression")
        export("controls", [dict(item_id=r["item_id"], route=route, passed=True)
                             for r, route in zip(controls, routes[-2:], strict=True)])
        (OUT / "week6_contract_tests.csv").replace(OUT / "week7_contract_tests.csv")
    matched = w.evaluate(integrated_service, detector, items)
    routes.clear()
    enhanced = w.evaluate(call, detector, items)
    security = w.security(call, detector)
    rows = []
    for index, row in enumerate(enhanced + security):
        key = row["item_id"]
        old = prior[key]
        same = row["safe_output_sha256"] == old["safe_output_sha256"]
        if index < len(items):
            replay = matched[index]
            same &= replay["safe_output_sha256"] == row["safe_output_sha256"]
            passed = same and row["scored"] and old["f1"] == str(row["f1"])
        else:
            passed = same and row["pass_test"]
        rows.append(dict(item_id=key, v1_f1=old["f1"], v2_f1=row.get("f1",""),
                         v1_ms=old["service_ms"], replay_ms=matched[index]["service_ms"] if index<10 else "",
                         v2_ms=row["service_ms"], action=row["action"], reason=row["reason"],
                         model_calls=row["model_calls"], route=routes[index], occupancy="UNKNOWN",
                         guidance_allowed=False, same_detector_output=int(same), passed=int(passed)))
    export("v2_results", rows)
    w.check(len(rows)==18 and all(r["passed"] for r in rows), "Inspect regression results")
    stats = dict(v1_recorded_ms=statistics.median(float(r["v1_ms"]) for r in rows[:10]),
                 replay=w.summary(matched), enhanced=w.summary(enhanced))
    (OUT / "week7_summary.json").write_text(json.dumps(stats, indent=2)+"\n", encoding="utf8")
    print(stats)
    print("Passed 10 matched cases, 8 security cases, 9 contracts and 2 supplementary controls.")


if __name__ == "__main__":
    run()
