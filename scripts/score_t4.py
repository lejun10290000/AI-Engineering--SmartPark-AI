"""Score the private Colab download against the frozen Week 5 references locally."""
import csv, hashlib, json, math, os, statistics, sys
from pathlib import Path
from zipfile import ZipFile
from scripts import week5_model_selection as w

def score(path, output):
    if output.resolve().is_relative_to(Path(__file__).resolve().parents[1] / "evaluation"):
        raise ValueError("Use a run directory outside the published evaluation folder.")
    run = json.loads(Path(path).read_text(encoding="utf8"))
    rows = run.pop("rows")
    assert run["gpu"] == "Tesla T4" and run["revision"] == "df939e661d8c52e80608d1ec566561aabd25a4e7"
    cases = w.load_cases(Path("evaluation/week5_private_eval.json"))
    result, counts = [], []
    with ZipFile(os.environ["SMARTPARK_FYP_INPUT_ZIP"]) as z:
        mb = z.read("manifest.json")
        assert hashlib.sha256(mb).hexdigest() == "11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612"
        records = {r["record_id"]:r for r in json.loads(mb)["records"]}
        for case, row in zip(cases, rows, strict=True):
            assert row["id"] == case["id"] and math.isfinite(row["ms"]) and row["ms"] > 0
            data = z.read(case["input_reference"])
            assert hashlib.sha256(data).hexdigest() == records[case["source_record_id"]]["sha256"]
            full = w.cv2.imdecode(w.np.frombuffer(data, w.np.uint8), 1)
            truth = w.crop_truth(case, records, full)
            boxes = row["boxes"]
            assert all(len(b)==4 and all(math.isfinite(v) for v in b) for b in boxes)
            counts.append(w.match_boxes(boxes, truth))
            f = w.detection_f1(*counts[-1])
            result.append(dict(candidate="rtdetr_r50vd",item_id=row["id"],status="OK",f1=round(f,4) if f is not None else "",
                latency_ms=round(row["ms"],3),device=run["gpu"],model_revision=run["revision"],
                prediction_sha256=w.prediction_sha256("rtdetr_r50vd",row["id"],boxes)))
    tp,fp,fn = map(sum,zip(*counts))
    assert tp+fn == 51
    summary = {k:run[k] for k in ["gpu","revision","python","torch","transformers","date"]}
    summary.update(model_id="PekingU/rtdetr_r50vd",planned=10,attempted=10,completed=10,scored=len(rows),errors=0,
        confidence_threshold=.25,iou_threshold=.5,tp=tp,fp=fp,fn=fn,precision=w.ratio(tp,tp+fp),recall=tp/51,
        f1=w.detection_f1(tp,fp,fn),median_latency_ms=statistics.median(r["ms"] for r in rows),
        groups_tp_fp_fn={k:list(map(sum,zip(*v))) for k,v in zip(["ordinary","dense","negative"],[counts[:6],counts[6:8],counts[8:]])})
    output.mkdir(parents=True,exist_ok=True)
    with (output/"week5_rtdetr_results.csv").open("w",newline="",encoding="utf8") as stream:
        writer=csv.DictWriter(stream,fieldnames=result[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
    (output/"week5_rtdetr_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    print(summary)

if __name__ == "__main__":
    score(sys.argv[1],Path(sys.argv[2]))
