#!/usr/bin/env python3
"""Optional RT-DETR R50vd run on the same Week 5 ten-item private test."""
import argparse,csv,hashlib,json,statistics,time
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
import torch
from transformers import pipeline

def iou(a,b):
 x1,y1=max(a[0],b[0]),max(a[1],b[1]);x2,y2=min(a[2],b[2]),min(a[3],b[3])
 inter=max(0,x2-x1)*max(0,y2-y1);aa=max(0,a[2]-a[0])*max(0,a[3]-a[1]);bb=max(0,b[2]-b[0])*max(0,b[3]-b[1])
 return inter/(aa+bb-inter) if aa+bb>inter else 0.0
def match(pred,truth):
 pairs=sorted(((iou(p,g),pi,gi) for pi,p in enumerate(pred) for gi,g in enumerate(truth) if iou(p,g)>=.5),reverse=True)
 up,ug=set(),set()
 for _,pi,gi in pairs:
  if pi not in up and gi not in ug:up.add(pi);ug.add(gi)
 return len(up),len(pred)-len(up),len(truth)-len(ug)
ap=argparse.ArgumentParser();ap.add_argument('--input-zip',type=Path,required=True)
ap.add_argument('--eval-json',type=Path,default=Path('evaluation/week5_private_eval.json'))
ap.add_argument('--lineage-json',type=Path,default=Path('evaluation/week5_source_lineage.json'))
ap.add_argument('--results-csv',type=Path,default=Path('runs/week5/week5_rtdetr_results.csv'))
ap.add_argument('--summary-json',type=Path,default=Path('runs/week5/week5_rtdetr_summary.json'))
ap.add_argument('--device',default='cpu');ap.add_argument('--threshold',type=float,default=.25);args=ap.parse_args()
published = Path(__file__).resolve().parents[1] / "evaluation"
if any(dest.resolve().is_relative_to(published) for dest in (args.results_csv, args.summary_json)):
    ap.error("Choose a run directory outside the published evaluation folder.")
if args.results_csv.resolve() == args.summary_json.resolve():
    ap.error("CSV and summary must have distinct paths.")
spec=args.eval_json.read_bytes().replace(b"\r\n",b"\n")
if hashlib.sha256(spec).hexdigest()!="1435fd80f2ce23ec3b4b847fafc99d2cdb8653afb1b5d5f692b9781ff305f5a5":raise ValueError("Unexpected evaluation set.")
items=json.loads(spec);lineage=json.loads(args.lineage_json.read_text(encoding="utf8"))
links={x['record_id']:x for x in lineage['entries']}
dev=int(args.device.split(':',1)[1]) if args.device.startswith('cuda:') and ':' in args.device else (0 if args.device=='cuda' else -1)
if dev>=0 and not torch.cuda.is_available():raise RuntimeError('CUDA requested but not available.')
detector=pipeline('object-detection',model='PekingU/rtdetr_r50vd',revision='df939e661d8c52e80608d1ec566561aabd25a4e7',device=dev,trust_remote_code=False)
revision='df939e661d8c52e80608d1ec566561aabd25a4e7'
_ = detector(Image.new('RGB',(520,1015)), threshold=args.threshold)
if dev>=0: torch.cuda.synchronize()
rows=[];total=[0,0,0];times=[]
with ZipFile(args.input_zip) as z:
 mb=z.read('manifest.json');mh=hashlib.sha256(mb).hexdigest()
 if not mh==lineage['private_manifest_sha256']=='11b270f4d4fb7c97cb81463505881cab037f497c514ad2a2f0e2a3af95d83612':raise ValueError('Private manifest SHA-256 differs from Topic 3 lineage.')
 records={x['record_id']:x for x in json.loads(mb)['records']}
 for item in items:
  record=records[item['source_record_id']];source=links[item['source_record_id']]
  if record['image_path']!=item['input_reference'] or source['image_path']!=item['input_reference']:raise ValueError('Source path mismatch.')
  payload=z.read(item['input_reference']);digest=hashlib.sha256(payload).hexdigest()
  if digest!=record['sha256'] or digest!=source['sha256']:raise ValueError('Source image SHA-256 mismatch.')
  full=Image.open(BytesIO(payload)).convert('RGB');W,H=full.size;x0,y0,x1,y1=item['crop_xyxy'];crop=full.crop((x0,y0,x1,y1));truth=[]
  for cls,xc,yc,bw,bh in record['boxes']:
   if int(cls)!=0:continue
   bx1,by1=(xc-bw/2)*W,(yc-bh/2)*H;bx2,by2=(xc+bw/2)*W,(yc+bh/2)*H
   ix1,iy1=max(bx1,x0),max(by1,y0);ix2,iy2=min(bx2,x1),min(by2,y1)
   area=max(0,bx2-bx1)*max(0,by2-by1);inter=max(0,ix2-ix1)*max(0,iy2-iy1)
   if area and inter/area>=.7:truth.append([ix1-x0,iy1-y0,ix2-x0,iy2-y0])
  if dev>=0:torch.cuda.synchronize()
  started=time.perf_counter();outputs=detector(crop,threshold=args.threshold)
  if dev>=0:torch.cuda.synchronize()
  latency=(time.perf_counter()-started)*1000;pred=[]
  for out in outputs:
   if str(out.get('label','')).lower()=='car':
    b=out['box'];pred.append([float(b['xmin']),float(b['ymin']),float(b['xmax']),float(b['ymax'])])
  tp,fp,fn=match(pred,truth);total[0]+=tp;total[1]+=fp;total[2]+=fn;times.append(latency)
  rows.append({'candidate':'rtdetr_r50vd','item_id':item['id'],'status':'OK','f1':2*tp/(2*tp+fp+fn) if tp+fp+fn else '',
    'latency_ms':round(latency,3),'device':args.device,'model_revision':revision,
    'prediction_sha256':hashlib.sha256(json.dumps(['rtdetr_r50vd',item['id'],sorted(pred)],separators=(',',':'),allow_nan=False).encode()).hexdigest()})
tp,fp,fn=total
p=tp/(tp+fp) if tp+fp else None
r=tp/(tp+fn) if tp+fn else None
f=2*tp/(2*tp+fp+fn) if tp+fp+fn else None
args.results_csv.parent.mkdir(parents=True,exist_ok=True)
with args.results_csv.open('w',newline='',encoding='utf-8') as stream:
 w=csv.DictWriter(stream,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
summary={'candidate':'rtdetr_r50vd','model_id':'PekingU/rtdetr_r50vd','checkpoint_revision':revision,
 'planned':10,'attempted':10,'completed':10,'scored':10,'errors':0,'tp':total[0],'fp':total[1],'fn':total[2],
 'precision':p,'recall':r,'f1':f,'median_latency_ms':statistics.median(times),'device':args.device,
 'confidence_threshold':args.threshold,'iou_threshold':.5,'model_card':'https://huggingface.co/PekingU/rtdetr_r50vd',
 'licence':'Apache-2.0','ground_truth':'Model-assisted visually reviewed pilot annotations; limited selection evidence.'}
args.summary_json.parent.mkdir(parents=True,exist_ok=True);args.summary_json.write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
