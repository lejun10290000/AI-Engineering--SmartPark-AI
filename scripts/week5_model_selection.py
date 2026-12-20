#!/usr/bin/env python3
"""Reproduce the ten-item SmartPark Topic 5 comparison locally.

The input ZIP stays local. HOG-SVM trains only on D03/D04 development images;
evaluation inputs are crops from D01/D05. Ground truth comes from manifest.json
and retains the pilot's model-assisted/visually reviewed annotation provenance.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, platform, time
from pathlib import Path
from zipfile import ZipFile
import cv2
import numpy as np
import sklearn
from sklearn.svm import LinearSVC

def iou(a,b):
    x1,y1=max(a[0],b[0]),max(a[1],b[1])
    x2,y2=min(a[2],b[2]),min(a[3],b[3])
    inter=max(0,x2-x1)*max(0,y2-y1)
    aa=max(0,a[2]-a[0])*max(0,a[3]-a[1])
    bb=max(0,b[2]-b[0])*max(0,b[3]-b[1])
    return inter/(aa+bb-inter) if aa+bb>inter else 0.0

def match(pred, truth, threshold=0.50):
    pairs=sorted([(iou(p,g),pi,gi) for pi,p in enumerate(pred)
                  for gi,g in enumerate(truth) if iou(p,g)>=threshold], reverse=True)
    used_p,used_g=set(),set()
    for _,pi,gi in pairs:
        if pi not in used_p and gi not in used_g:
            used_p.add(pi); used_g.add(gi)
    tp=len(used_p)
    return tp,len(pred)-tp,len(truth)-len(used_g)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-zip",type=Path,required=True)
    ap.add_argument("--eval-json",type=Path,default=Path("evaluation/week5_private_eval.json"))
    ap.add_argument("--week3-manifest",type=Path,default=Path("data/week3_manifest.json"),
                    help="Audited Topic 3 manifest used to verify each referenced source image hash.")
    ap.add_argument("--results-csv",type=Path,default=Path("evaluation/week5_evaluation_results.csv"))
    ap.add_argument("--predictions-json",type=Path,default=Path("evaluation/week5_predictions_local.json"))
    ap.add_argument("--summary-json",type=Path,default=Path("evaluation/week5_evaluation_summary.json"))
    args=ap.parse_args()
    items=json.loads(args.eval_json.read_text(encoding="utf-8"))
    if len(items)!=10: raise ValueError("Expected exactly ten evaluation items.")
    with ZipFile(args.input_zip) as z:
        manifest=json.loads(z.read("manifest.json"))
        records={r["record_id"]:r for r in manifest["records"]}
        if not args.week3_manifest.is_file():
            raise FileNotFoundError(
                f"Audited Topic 3 manifest not found: {args.week3_manifest}. "
                "Run from the repository root or pass --week3-manifest."
            )
        week3=json.loads(args.week3_manifest.read_text(encoding="utf-8"))
        week3_records={r["record_id"]:r for r in week3.get("records", [])}

        def verify_lineage(record):
            record_id=record["record_id"]
            audited=week3_records.get(record_id)
            if audited is None:
                raise ValueError(f"{record_id}: record is absent from data/week3_manifest.json.")
            if audited.get("image_path") != record.get("image_path"):
                raise ValueError(f"{record_id}: private archive path differs from Topic 3 lineage.")
            payload=z.read(record["image_path"])
            actual=hashlib.sha256(payload).hexdigest()
            expected_private=record.get("sha256")
            expected_week3=audited.get("sha256")
            if not expected_private or not expected_week3:
                raise ValueError(f"{record_id}: missing SHA-256 in one of the manifests.")
            if actual != expected_private or actual != expected_week3:
                raise ValueError(f"{record_id}: SHA-256 mismatch against private and/or Topic 3 manifest.")
            return payload

        images={}
        for item in items:
            record=records[item["source_record_id"]]
            if record["image_path"]!=item["input_reference"]:
                raise ValueError(f"{item['id']}: source record/path mismatch.")
            if item["input_reference"] not in images:
                raw=np.frombuffer(verify_lineage(record),np.uint8)
                images[item["input_reference"]]=cv2.imdecode(raw,cv2.IMREAD_COLOR)

        empty_record=next(
            (r for r in manifest["records"] if r.get("image_path")=="images/detector/train/empty_board.jpg"),
            None,
        )
        if empty_record is None:
            raise ValueError("D02 empty-board reference is missing from the private source manifest.")
        empty_payload=verify_lineage(empty_record)
        empty=cv2.imdecode(np.frombuffer(empty_payload,np.uint8),cv2.IMREAD_COLOR)

        # HOG + Linear SVM feature extractor
        hog=cv2.HOGDescriptor((48,96),(16,16),(8,8),(8,8),9)
        def feature(patch):
            gray=cv2.cvtColor(patch,cv2.COLOR_BGR2GRAY) if patch.ndim==3 else patch
            gray=cv2.equalizeHist(gray)
            interp=cv2.INTER_AREA if gray.shape[1]>=48 and gray.shape[0]>=96 else cv2.INTER_CUBIC
            canonical=cv2.resize(gray,(48,96),interpolation=interp)
            return hog.compute(canonical).reshape(-1)
        rng=np.random.default_rng(3563)
        positives=[]; negatives=[]
        train=[r for r in manifest["records"] if r.get("kind")=="detector_image"
               and r.get("image_kind")=="board_crop" and r.get("source_id") in ("D03","D04")]
        verified_training_records=0
        for r in train:
            training_payload=verify_lineage(r)
            verified_training_records+=1
            im=cv2.imdecode(np.frombuffer(training_payload,np.uint8),cv2.IMREAD_COLOR)
            h,w=im.shape[:2]; boxes=[]
            for cls,xc,yc,bw,bh in r.get("boxes",[]):
                if int(cls)!=0: continue
                x1=max(0,int((xc-bw/2)*w)); y1=max(0,int((yc-bh/2)*h))
                x2=min(w,int((xc+bw/2)*w)); y2=min(h,int((yc+bh/2)*h))
                boxes.append((x1,y1,x2,y2))
                px=max(2,int((x2-x1)*.08)); py=max(2,int((y2-y1)*.06))
                patch=im[max(0,y1-py):min(h,y2+py),max(0,x1-px):min(w,x2+px)]
                if patch.size and patch.shape[1]>patch.shape[0]:
                    patch=cv2.rotate(patch,cv2.ROTATE_90_CLOCKWISE)
                if patch.size: positives.append(feature(patch))
            for yy in range(0,h-96,40):
                for xx in range(0,w-48,40):
                    if len(negatives)>1800: break
                    overlap=False
                    for x1,y1,x2,y2 in boxes:
                        ix1=max(xx,x1); iy1=max(yy,y1); ix2=min(xx+48,x2); iy2=min(yy+96,y2)
                        if max(0,ix2-ix1)*max(0,iy2-iy1)/(48*96)>.03:
                            overlap=True; break
                    if not overlap and rng.random()<.30:
                        negatives.append(feature(im[yy:yy+96,xx:xx+48]))
                if len(negatives)>1800: break
        if not positives or not negatives: raise ValueError("Training positives/negatives missing.")
        svm=LinearSVC(C=.005,class_weight="balanced",random_state=3563,max_iter=10000,dual="auto")
        svm.fit(np.vstack(positives+negatives).astype(np.float32),
                np.array([1]*len(positives)+[0]*len(negatives)))
        hog.setSVMDetector(np.append(svm.coef_.ravel().astype(np.float32),np.float32(svm.intercept_[0])))
        print(f"HOG-SVM training: {len(positives)} positive and {len(negatives)} negative windows from D03/D04.")
        print(f"Lineage verified: {len(images)} evaluation source images + {verified_training_records} training images + D02 reference against data/week3_manifest.json.")

        def nms(boxes,scores,threshold=.25):
            order=np.argsort(scores)[::-1]; keep=[]
            while len(order):
                i=order[0]; keep.append(i); rest=[]
                for j in order[1:]:
                    if iou(boxes[i],boxes[j])<threshold: rest.append(j)
                order=np.asarray(rest,dtype=int)
            return keep

        def detect_hog(im):
            gray=cv2.equalizeHist(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY))
            rects,weights=hog.detectMultiScale(gray,.15,(8,8),(0,0),1.03,1,False)
            boxes=[]; scores=[]
            for (x,y,w,h),score in zip(rects,weights):
                if score>=.15:
                    boxes.append([int(x),int(y),int(x+w),int(y+h)]); scores.append(float(score))
            return [boxes[i] for i in nms(boxes,scores)] if boxes else []

        def detect_difference(full,crop):
            x0,y0,x1,y1=crop; h,w=full.shape[:2]
            ref=cv2.resize(empty,(w,h),interpolation=cv2.INTER_AREA)
            a=cv2.cvtColor(full[y0:y1,x0:x1],cv2.COLOR_BGR2LAB).astype(np.int16)
            b=cv2.cvtColor(ref[y0:y1,x0:x1],cv2.COLOR_BGR2LAB).astype(np.int16)
            diff=cv2.GaussianBlur(np.max(np.abs(a-b),axis=2).astype(np.uint8),(5,5),0)
            _,mask=cv2.threshold(diff,25,255,cv2.THRESH_BINARY)
            mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
            mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
            contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            out=[]
            for c in contours:
                x,y,ww,hh=cv2.boundingRect(c); area=cv2.contourArea(c); ratio=ww/max(hh,1)
                if 350<=area<=11000 and 16<=ww<=135 and 22<=hh<=155 and .22<=ratio<=3.2:
                    out.append([x,y,x+ww,y+hh])
            return out

        rows=[]; dump={}; summaries={}
        for candidate in ("hog_svm","empty_template_difference"):
            totals={"tp":0,"fp":0,"fn":0}; latencies=[]
            for item in items:
                full=images[item["input_reference"]]
                x0,y0,x1,y1=item["crop_xyxy"]
                crop=full[y0:y1,x0:x1].copy()
                record=records[item["source_record_id"]]; h,w=full.shape[:2]; truth=[]
                for cls,xc,yc,bw,bh in record.get("boxes",[]):
                    if int(cls)!=0: continue
                    bx1=(xc-bw/2)*w; by1=(yc-bh/2)*h
                    bx2=(xc+bw/2)*w; by2=(yc+bh/2)*h
                    ix1=max(bx1,x0); iy1=max(by1,y0); ix2=min(bx2,x1); iy2=min(by2,y1)
                    area=max(0,bx2-bx1)*max(0,by2-by1)
                    inter=max(0,ix2-ix1)*max(0,iy2-iy1)
                    if area and inter/area>=.70:
                        truth.append([ix1-x0,iy1-y0,ix2-x0,iy2-y0])
                expected_count=int(item['ground_truth']['box_count'])
                if len(truth)!=expected_count:
                    raise ValueError(f"{item['id']}: manifest/crop produced {len(truth)} boxes but evaluation JSON declares {expected_count}.")
                t=time.perf_counter()
                pred=detect_hog(crop) if candidate=="hog_svm" else detect_difference(full,item["crop_xyxy"])
                latency=(time.perf_counter()-t)*1000
                tp,fp,fn=match(pred,truth); totals["tp"]+=tp; totals["fp"]+=fp; totals["fn"]+=fn
                latencies.append(latency)
                precision=tp/(tp+fp) if tp+fp else None
                recall=tp/(tp+fn) if tp+fn else None
                f1=2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
                rows.append({"candidate":candidate,"item_id":item["id"],"status":"OK","tp":tp,"fp":fp,"fn":fn,
                             "precision":round(precision,4) if precision is not None else "",
                             "recall":round(recall,4) if recall is not None else "",
                             "f1":round(f1,4) if f1 is not None else "",
                             "latency_ms":round(latency,3),"device":"CPU","model_revision":"local baseline v1",
                             "notes":f"predictions={len(pred)}; ground_truth={len(truth)}"})
                dump.setdefault(candidate,[]).append({"item_id":item["id"],"predictions":pred,"ground_truth":truth,
                                                       "latency_ms":round(latency,3),"tp":tp,"fp":fp,"fn":fn})
            tp,fp,fn=totals["tp"],totals["fp"],totals["fn"]
            p=tp/(tp+fp) if tp+fp else 0; r=tp/(tp+fn) if tp+fn else 0
            f1=2*p*r/(p+r) if p+r else 0
            summaries[candidate]={"planned":10,"attempted":10,"completed":10,"errors":0,**totals,
              "precision":p,"recall":r,"f1":f1,"median_latency_ms":float(np.median(latencies)),
              "device":"CPU","ground_truth":"model-assisted visually reviewed pilot annotations; limited selection evidence",
              "opencv_version":cv2.__version__,"scikit_learn_version":sklearn.__version__,
              "python_version":platform.python_version(),
              "timing_boundary":"Per-crop detector processing only; ZIP read/decode, model training and output writing excluded.",
              "training_scope":"HOG-SVM trained on D03/D04; empty-template baseline uses D02 empty-board reference.",
              "lineage_manifest":"data/week3_manifest.json",
              "lineage_check":"SHA-256 checked against archive manifest.json and audited Topic 3 week3_manifest.json for all evaluation, training and D02 reference images.",
              "cpu_environment":platform.processor() or platform.machine(),
              "logical_cpu_count":__import__("os").cpu_count()}
            print(candidate,summaries[candidate])
    args.results_csv.parent.mkdir(parents=True,exist_ok=True)
    with args.results_csv.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0].keys())); writer.writeheader(); writer.writerows(rows)
    args.predictions_json.parent.mkdir(parents=True,exist_ok=True)
    args.predictions_json.write_text(json.dumps({"summaries":summaries,"predictions":dump},indent=2)+"\n")
    summaries["rtdetr_r50vd"]={"status":"Not Tested","model_id":"PekingU/rtdetr_r50vd",
      "planned":10,"attempted":0,"completed":0,"scored":0,"errors":0,
      "reason":"Transformers install failed because the package index could not be resolved (DNS/network unavailable). No weights downloaded and no inference metrics claimed.",
      "recovery_action":"Run scripts/week5_run_rtdetr.py in an internet-enabled approved runtime on the same ten-item JSON and ZIP.",
      "documentary_evidence":"https://huggingface.co/PekingU/rtdetr_r50vd"}
    args.summary_json.parent.mkdir(parents=True,exist_ok=True)
    args.summary_json.write_text(json.dumps(summaries,indent=2)+"\n")

if __name__=="__main__":
    main()
