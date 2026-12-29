#!/usr/bin/env python3
"""Reproduce the SmartPark Topic 5 HOG-SVM and HOG-Random-Forest comparison.

Training: D03/D04 development board images only.
Evaluation: the ten D01/D05 crops in evaluation/week5_private_eval.json.
Before scoring, the runner checks each used image against the private ZIP
manifest and the Topic 3-derived evaluation/week5_source_lineage.json.
Ground-truth boxes are model-assisted, visually reviewed pilot annotations.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, platform, statistics, time, os
from pathlib import Path
from zipfile import ZipFile
import cv2
import numpy as np
import sklearn
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier

def box_iou(a,b):
    x1,y1=max(a[0],b[0]),max(a[1],b[1]); x2,y2=min(a[2],b[2]),min(a[3],b[3])
    inter=max(0,x2-x1)*max(0,y2-y1)
    aa=max(0,a[2]-a[0])*max(0,a[3]-a[1]); bb=max(0,b[2]-b[0])*max(0,b[3]-b[1])
    return inter/(aa+bb-inter) if aa+bb>inter else 0.0

def match_boxes(pred, truth, threshold=.50):
    pairs=sorted(((box_iou(p,g),pi,gi) for pi,p in enumerate(pred)
                  for gi,g in enumerate(truth) if box_iou(p,g)>=threshold), reverse=True)
    used_p,used_g=set(),set()
    for _,pi,gi in pairs:
        if pi not in used_p and gi not in used_g: used_p.add(pi); used_g.add(gi)
    tp=len(used_p)
    return tp,len(pred)-tp,len(truth)-tp

def nms(boxes,scores,threshold=.25):
    if not boxes: return []
    order=np.argsort(scores)[::-1]; keep=[]
    while len(order):
        i=int(order[0]); keep.append(i); rest=[]
        for j in order[1:]:
            j=int(j)
            if box_iou(boxes[i],boxes[j])<threshold: rest.append(j)
        order=np.asarray(rest,dtype=int)
    return [boxes[i] for i in keep]

def ratio(a,b): return a/b if b else None

def detection_f1(tp, fp, fn):
    """An empty reference and empty prediction give undefined F1."""
    return ratio(2*tp, 2*tp+fp+fn)


def cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as info:
            for line in info:
                if line.lower().startswith("model name") and ":" in line:
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()

def fit_svm(archive, manifest, linked):
    hog=cv2.HOGDescriptor((48,96),(16,16),(8,8),(8,8),9)
    def feature(patch):
        gray=cv2.cvtColor(patch,cv2.COLOR_BGR2GRAY) if patch.ndim==3 else patch
        gray=cv2.equalizeHist(gray)
        interp=cv2.INTER_AREA if gray.shape[1]>=48 and gray.shape[0]>=96 else cv2.INTER_CUBIC
        resized=cv2.resize(gray,(48,96),interpolation=interp)
        return hog.compute(resized).reshape(-1)

    # Shared training set and fixed seed for both classifiers.
    rng=np.random.default_rng(3563); positives=[]; negatives=[]; train_count=0
    training_hashes={}
    training=[r for r in manifest["records"] if r.get("kind")=="detector_image"
              and r.get("image_kind")=="board_crop" and r.get("source_id") in ("D03","D04")]
    for record in training:
        source=linked.get(record["record_id"])
        if not source or source["image_path"]!=record["image_path"]:
            raise ValueError(f"Training image missing from Topic 3 lineage: {record['record_id']}")
        payload=archive.read(record["image_path"]); digest=hashlib.sha256(payload).hexdigest()
        if digest!=record["sha256"] or digest!=source["sha256"]:
            raise ValueError(f"Training image SHA-256 mismatch: {record['record_id']}")
        training_hashes[record["record_id"]]=digest
        image=cv2.imdecode(np.frombuffer(payload,np.uint8),cv2.IMREAD_COLOR)
        if image is None: raise ValueError(f"Training image decode failed: {record['record_id']}")
        train_count+=1; h,w=image.shape[:2]; gt=[]
        for cls,xc,yc,bw,bh in record.get("boxes",[]):
            if int(cls)!=0: continue
            x1=max(0,int((xc-bw/2)*w)); y1=max(0,int((yc-bh/2)*h))
            x2=min(w,int((xc+bw/2)*w)); y2=min(h,int((yc+bh/2)*h)); gt.append((x1,y1,x2,y2))
            padx=max(2,int((x2-x1)*.08)); pady=max(2,int((y2-y1)*.06))
            patch=image[max(0,y1-pady):min(h,y2+pady),max(0,x1-padx):min(w,x2+padx)]
            if patch.size and patch.shape[1]>patch.shape[0]: patch=cv2.rotate(patch,cv2.ROTATE_90_CLOCKWISE)
            if patch.size: positives.append(feature(patch))
        for y in range(0,h-96,40):
            for x in range(0,w-48,40):
                if len(negatives)>1800: break
                overlap=False
                for x1,y1,x2,y2 in gt:
                    ix1,iy1=max(x,x1),max(y,y1); ix2,iy2=min(x+48,x2),min(y+96,y2)
                    if max(0,ix2-ix1)*max(0,iy2-iy1)/(48*96)>.03:
                        overlap=True; break
                if not overlap and rng.random()<.30: negatives.append(feature(image[y:y+96,x:x+48]))
            if len(negatives)>1800: break
    if not positives or not negatives: raise ValueError("Training requires positive and negative windows.")
    X=np.vstack(positives+negatives).astype(np.float32)
    y=np.asarray([1]*len(positives)+[0]*len(negatives))

    svm=LinearSVC(C=.005,class_weight="balanced",random_state=3563,max_iter=10000,dual="auto")
    started=time.perf_counter(); svm.fit(X,y); svm_train_s=time.perf_counter()-started
    hog.setSVMDetector(np.append(svm.coef_.ravel().astype(np.float32),np.float32(svm.intercept_[0])))

    return hog, feature, X, y, training_hashes, svm_train_s

def detect_svm(hog, crop):
    # OpenCV builds can fail on crops smaller than the fixed descriptor.
    # No pyramid level can contain a valid window in this case.
    if crop.shape[0] < 96 or crop.shape[1] < 48:
        return []
    gray=cv2.equalizeHist(cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY))
    rects,weights=hog.detectMultiScale(gray,.15,(8,8),(0,0),1.03,1,False)
    boxes=[]; scores=[]
    for (x,y0,w,h),score in zip(rects,weights):
        if score>=.15: boxes.append([int(x),int(y0),int(x+w),int(y0+h)]); scores.append(float(score))
    return nms(boxes,scores,.25)

def crop_truth(item, records, full):
    x0,y0,x1,y1=item["crop_xyxy"]
    source=records[item["source_record_id"]]; H,W=full.shape[:2]; truth=[]
    for cls,xc,yc,bw,bh in source["boxes"]:
        if int(cls)!=0: continue
        bx1,by1=(xc-bw/2)*W,(yc-bh/2)*H; bx2,by2=(xc+bw/2)*W,(yc+bh/2)*H
        ix1,iy1=max(bx1,x0),max(by1,y0); ix2,iy2=min(bx2,x1),min(by2,y1)
        area=max(0,bx2-bx1)*max(0,by2-by1); inter=max(0,ix2-ix1)*max(0,iy2-iy1)
        if area and inter/area>=.70: truth.append([ix1-x0,iy1-y0,ix2-x0,iy2-y0])
    return truth


def prediction_sha256(candidate, item_id, predictions):
    """Stable reference to a detector output. No input pixels or reference labels."""
    packet = [candidate, item_id, sorted(predictions)]
    data = json.dumps(packet, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def load_cases(path):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != "1435fd80f2ce23ec3b4b847fafc99d2cdb8653afb1b5d5f692b9781ff305f5a5":
        raise ValueError("Week 5 evaluation input or rubric changed.")
    return json.loads(data)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-zip",type=Path,required=True)
    ap.add_argument("--eval-json",type=Path,default=Path("evaluation/week5_private_eval.json"))
    ap.add_argument("--lineage-json",type=Path,default=Path("evaluation/week5_source_lineage.json"))
    ap.add_argument("--results-csv",type=Path,default=Path("runs/week5/week5_evaluation_results.csv"))
    ap.add_argument("--summary-json",type=Path,default=Path("runs/week5/week5_evaluation_summary.json"))
    ap.add_argument("--rf-threshold",type=float,default=.65)
    args=ap.parse_args()
    published = Path(__file__).resolve().parents[1] / "evaluation"
    if any(dest.resolve().is_relative_to(published) for dest in (args.results_csv, args.summary_json)):
        ap.error("Choose a run directory outside the published evaluation folder.")
    if args.results_csv.resolve() == args.summary_json.resolve():
        ap.error("CSV and summary must have distinct paths.")

    items=load_cases(args.eval_json)
    if len(items)!=10 or len({x["id"] for x in items})!=10:
        raise ValueError("Expected exactly ten unique evaluation items.")
    lineage=json.loads(args.lineage_json.read_text(encoding="utf-8"))
    linked={x["record_id"]:x for x in lineage["entries"]}
    summaries={}; rows=[]
    with ZipFile(args.input_zip) as archive:
        manifest_bytes=archive.read("manifest.json")
        private_hash=hashlib.sha256(manifest_bytes).hexdigest()
        if not private_hash == lineage["private_manifest_sha256"] == "11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612":
            raise ValueError("Private manifest SHA-256 differs from the Topic 3-derived lineage record.")
        manifest=json.loads(manifest_bytes)
        records={x["record_id"]:x for x in manifest["records"]}

        # Verify the evaluation source images before decoding.
        images={}; image_hashes={}
        for item in items:
            record=records.get(item["source_record_id"]); source=linked.get(item["source_record_id"])
            if not record or not source or record["image_path"]!=item["input_reference"] or source["image_path"]!=item["input_reference"]:
                raise ValueError(f"{item['id']}: source path/record does not match both manifests.")
            payload=archive.read(item["input_reference"]); digest=hashlib.sha256(payload).hexdigest()
            if digest!=record["sha256"] or digest!=source["sha256"]:
                raise ValueError(f"{item['id']}: source image SHA-256 mismatch.")
            images[item["input_reference"]]=cv2.imdecode(np.frombuffer(payload,np.uint8),cv2.IMREAD_COLOR)
            image_hashes[item["source_record_id"]]=digest
            if images[item["input_reference"]] is None: raise ValueError(f"{item['id']}: image decode failed.")

        hog,feature,X,y,training_hashes,svm_train_s=fit_svm(archive, manifest, linked)
        train_count=len(training_hashes)
        positive_count=int(y.sum())
        rf=RandomForestClassifier(n_estimators=60,max_depth=12,min_samples_leaf=2,max_features=.08,
                                  class_weight="balanced",random_state=3563,n_jobs=3)
        started=time.perf_counter(); rf.fit(X,y); rf_train_s=time.perf_counter()-started

        def detect_rf(crop):
            gray=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY); boxes=[]; scores=[]
            for ww,hh in ((40,88),(48,96),(56,112)):
                feats=[]; coords=[]
                for y0 in range(0,max(1,gray.shape[0]-hh+1),16):
                    for x0 in range(0,max(1,gray.shape[1]-ww+1),16):
                        patch=gray[y0:y0+hh,x0:x0+ww]
                        if patch.shape[:2]!=(hh,ww): continue
                        feats.append(feature(patch)); coords.append([x0,y0,x0+ww,y0+hh])
                if feats:
                    probs=rf.predict_proba(np.vstack(feats).astype(np.float32))[:,1]
                    for box,score in zip(coords,probs):
                        if float(score)>=args.rf_threshold: boxes.append(box); scores.append(float(score))
            return nms(boxes,scores,.25)

        for name,detector,train_s in (("hog_svm",lambda crop: detect_svm(hog,crop),svm_train_s),("hog_random_forest",detect_rf,rf_train_s)):
            total={"tp":0,"fp":0,"fn":0}; lats=[]
            for item in items:
                try:
                    full = images[item["input_reference"]]
                    x0, y0, x1, y1 = item["crop_xyxy"]
                    crop = full[y0:y1, x0:x1].copy()
                    truth = crop_truth(item, records, full)
                    started = time.perf_counter()
                    pred = detector(crop)
                    latency = (time.perf_counter() - started) * 1000
                    tp, fp, fn = match_boxes(pred, truth)
                    fingerprint = prediction_sha256(name, item["id"], pred)
                except Exception as exc:
                    # Keep the failure visible without publishing paths or raw data.
                    rows.append(dict(candidate=name, item_id=item["id"], device="CPU",
                                     model_revision=name+"_v1", status="ERROR:"+type(exc).__name__,
                                     f1="", latency_ms="", prediction_sha256=""))
                    continue
                for key, value in zip(("tp", "fp", "fn"), (tp, fp, fn)):
                    total[key] += value
                lats.append(latency)
                f = detection_f1(tp, fp, fn)
                rows.append(dict(candidate=name, item_id=item["id"], status="OK", tp=tp, fp=fp, fn=fn,
                                 f1=round(f, 4) if f is not None else "", latency_ms=round(latency, 3),
                                 device="CPU", model_revision=name+"_v1", prediction_sha256=fingerprint))
            tp, fp, fn = total["tp"], total["fp"], total["fn"]
            p, r = ratio(tp, tp+fp), ratio(tp, tp+fn)
            f = detection_f1(tp, fp, fn)
            summaries[name]={"planned":len(items), "attempted":len(items), "completed":len(lats),
                "scored":len(lats), "errors":len(items)-len(lats), **total,
                "precision":p,"recall":r,"f1":f,"median_latency_ms":statistics.median(lats) if lats else None,
                "training_seconds":train_s,"training_images":train_count,"training_positive_windows":positive_count,
                "training_negative_windows":len(y)-positive_count,"training_feature_rows":len(y),
                "device":"CPU","source_hashes_verified":image_hashes,
                "training_hashes_verified":training_hashes,"private_manifest_sha256":private_hash,
                "lineage_manifest":"evaluation/week5_source_lineage.json (derived from data/week3_manifest.json)",
                "numpy_version":np.__version__, "python_version":platform.python_version(),"opencv_version":cv2.__version__,
                "scikit_learn_version":sklearn.__version__,
                "cpu_model":cpu_model(),
                "logical_cpu_count":os.cpu_count(),
                "hog_configuration":"window 48x96; block 16x16; block stride 8x8; cell 8x8; 9 bins; grayscale histogram equalisation",
                "timing_boundary":"Per-crop detector processing; model training, ZIP reads, image decoding and output writing excluded.",
                "cost_tco":{"hosted_api_fee":"0 for A/B; no hosted API used",
                            "software_licence_payment":"No additional licence payment incurred; retain Apache-2.0 and BSD 3-Clause notices",
                            "compute_invoice":"N.V.","electricity":"N.V.","annotation_and_engineering_labour":"N.V.",
                            "hardware_depreciation":"N.V.","note":"No API fee does not imply zero total cost; full monetary TCO was not measured."},
                "note":"Detection subtask only; annotation provenance is model-assisted and visually reviewed."}

    scenario_groups={"ordinary_vehicle_crops":[f"E{i:02d}" for i in range(1,7)],
                     "dense_scene_crops":["E07","E08"],"negative_control_crops":["E09","E10"]}
    for candidate, summary in summaries.items():
        breakdown={}
        for group, ids in scenario_groups.items():
            subset=[row for row in rows if row["candidate"]==candidate and row["item_id"] in ids and row["status"] == "OK"]
            tp=sum(int(row["tp"]) for row in subset); fp=sum(int(row["fp"]) for row in subset); fn=sum(int(row["fn"]) for row in subset)
            p=tp/(tp+fp) if tp+fp else None; rec=tp/(tp+fn) if tp+fn else None
            f=detection_f1(tp, fp, fn)
            breakdown[group]={"items":len(subset),"tp":tp,"fp":fp,"fn":fn,
                              "precision":p,"recall":rec,"f1":f,
                              "median_latency_ms":statistics.median(float(row["latency_ms"]) for row in subset) if subset else None}
        summary["scenario_breakdown"]=breakdown

    # The T4 measurement has a separate device, timestamp and evidence file.
    args.results_csv.parent.mkdir(parents=True,exist_ok=True)
    # Keep per-item counts private. Totals are computed above before export.
    public_fields = ("candidate", "item_id", "status", "f1", "latency_ms", "device",
                     "model_revision", "prediction_sha256")
    public = [{k: row[k] for k in public_fields} for row in rows]
    with args.results_csv.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=public_fields,lineterminator="\n"); writer.writeheader(); writer.writerows(public)
    args.summary_json.parent.mkdir(parents=True,exist_ok=True)
    args.summary_json.write_text(json.dumps(summaries,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summaries,indent=2))
    if any(summary["errors"] for summary in summaries.values()):
        raise SystemExit("Incomplete evaluation. Check error statuses in the results CSV.")

if __name__=="__main__":
    main()
