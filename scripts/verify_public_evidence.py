"""Verify this release without loading images, model weights or executable pickle objects."""
import csv
import hashlib
import json
import pickletools
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify():
    part_b = "data/processed/image_manifest.csv"
    part_c = "data/pipeline_v1/images/image_manifest.csv"
    manifest = load("data/week3_manifest.json")
    run = load("data/pipeline_v1/images/pipeline_manifest.json")
    require(sha(part_b) == sha(part_c) == run["run_index_sha256"] ==
            run["prepared_index_sha256"] == manifest["index_sha256"], "Week 3 index drift")
    index = records(part_b)
    require(len(index) == len({r["record_id"] for r in index}) == 285, "Week 3 IDs")
    require(set(index[0]) == set("record_id kind source_id image_path sha256 width height mode "
                                 "capture_date frame seconds window annotation_origin".split()), "Index fields")
    cleaned = [json.loads(line) for line in
               (ROOT / "data/prepared_chunks_clean.jsonl").read_text(encoding="utf-8").splitlines()]
    keys = ("record_id", "image_path", "sha256", "kind", "source_id")
    for ref, row in zip(index, cleaned, strict=True):
        expected = {k: ref[k] for k in keys}
        expected["review_manifest_sha256"] = manifest["private_manifest_sha256"]
        require(row == expected, "Week 4 must contain only approved references")
    # Verify the binary export by digest and permitted operations, without executing it.
    data = (ROOT / "data/chunks_clean.pkl").read_bytes()
    require(hashlib.sha256(data).hexdigest() == "71209e88d209a2b683fa02495da22cc554d751d86216acc3a28872e3d54a978a", "Unexpected pickle export")
    allowed = set("PROTO FRAME MARK EMPTY_LIST EMPTY_DICT MEMOIZE BINGET LONG_BINGET "
                  "SHORT_BINUNICODE BINUNICODE SETITEMS APPENDS STOP".split())
    require(all(op.name in allowed for op, _, _ in pickletools.genops(data)), "Unexpected pickle op")
    cases = load("evaluation/week5_private_eval.json")
    ids = {f"E{i:02d}" for i in range(1, 11)}
    require(len(cases) == 10 and {x["id"] for x in cases} == ids, "Week 5 input coverage")
    for c in cases:
        require(not {"ground_truth", "boxes", "box_count", "label", "expected"} & c.keys(),
                "Private labels in public specification")
    scores = records("evaluation/week5_evaluation_results.csv")
    require(len(scores) == 20 and {(r["candidate"], r["item_id"]) for r in scores}
            == {(m, i) for m in ("hog_svm", "hog_random_forest") for i in ids}, "Week 5 pairs")
    require(all(re.fullmatch("[a-f0-9]{64}", r["prediction_sha256"]) and r["status"] == "OK"
                for r in scores), "Missing output reference")
    undefined = {(r["candidate"], r["item_id"]) for r in scores if not r["f1"]}
    require(undefined == {(m, i) for m in ("hog_svm", "hog_random_forest") for i in ("E09", "E10")},
            "Unexpected undefined scores")
    require(all(float(r["f1"]) == 0 for r in scores if r["candidate"] == "hog_random_forest"
                and r["item_id"] in ("E03", "E05")), "Missed positives must score zero")
    contracts = records("evaluation/week6_contract_tests.csv")
    require(len(contracts) == 9 and all(r["passed"] == "True" for r in contracts), "Contracts")
    extra = records("evaluation/week6_supplementary_controls.csv")
    require(len(extra) == 2 and {r["item_id"] for r in extra} == {"N01", "N02"} and
            all(r["window_eligible"] == r["valid_run"] == r["empty_output"] == "1" for r in extra),
            "Supplementary checks")
    comparison = records("evaluation/week6_configuration_comparison.csv")
    final = records("evaluation/week6_integration_results.csv")
    security = records("evaluation/week6_security_tests.csv")
    for group in (scores, comparison, final, security, extra):
        require(not set("tp fp fn proposals ground_truth notes boxes box_count".split()) &
                group[0].keys(), "Per-case counts or raw fields in public CSV")
    require(len(comparison) == 30 and {(r["config"],r["item_id"]) for r in comparison}
            == {(v,i) for v in ("V1","V2","V3") for i in ids}, "Comparison coverage")
    require(all(r["same_predictions_as_w5_replay"] == "1" for r in comparison if r["config"] == "V1"),
            "Week 5 to Week 6 prediction drift")
    chosen = load("config/promotion_v1.json")["selected"]
    selected = {r["item_id"]:r["safe_output_sha256"] for r in comparison if r["config"] == chosen}
    require(len(final) == 18 and selected ==
            {r["item_id"]:r["safe_output_sha256"] for r in final if r["item_id"] in ids},
            "Week 6 regression")
    for group in (security, [r for r in final if r["item_id"].startswith("S")]):
        require(len(group) == 8 and all(r["pass_test"] == "1" for r in group), "Guardrails")
    gpu = load("evaluation/week5_rtdetr_summary.json")
    screen = records("evaluation/week5_rtdetr_results.csv")
    require(gpu == load("evaluation/week5_evaluation_summary.json")["rtdetr_r50vd"],
            "Inconsistent T4 summaries")
    require(gpu["gpu"] == "Tesla T4" and gpu["scored"] == 10 and gpu["errors"] == 0
            and (gpu["tp"], gpu["fp"], gpu["fn"]) == (0, 0, 51)
            and gpu["precision"] is None and gpu["recall"] == gpu["f1"] == 0, "T4 totals")
    require(len(screen) == 10 and {r["item_id"] for r in screen} == ids, "T4 coverage")
    require(set(screen[0]) == set("candidate item_id status f1 latency_ms device model_revision prediction_sha256".split()), "T4 fields")
    for r in screen:
        key = r["item_id"]
        reference = json.dumps(["rtdetr_r50vd", key, []], separators=(",", ":")).encode()
        require(r["prediction_sha256"] == hashlib.sha256(reference).hexdigest()
                and r["model_revision"] == gpu["revision"] and r["status"] == "OK"
                and r["device"] == gpu["gpu"] and float(r["latency_ms"]) > 0
                and r["f1"] == ("" if key in ("E09", "E10") else "0.0"), "T4 row " + key)
    bundle = load("config/integration_bundle_v1.json")
    for path, expected in bundle["sha256"].items():
        require((ROOT / path).resolve().is_relative_to(ROOT) and sha(path) == expected, path)
    print("PASS: 285 references, 20 CPU and 10 T4 outputs, 30 comparisons, 18 regression cases and bundle hashes")


if __name__ == "__main__":
    verify()
