#!/usr/bin/env python3
"""Optional RT-DETR run for the same SmartPark ten-item evaluation.

Install transformers, accelerate, torch and pillow first. First run requires
internet to download PekingU/rtdetr_r50vd. Private ZIP and images remain local.
"""
import argparse,csv,json,time
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from PIL import Image
import torch
from transformers import pipeline

def iou(a,b):
 x1,y1=max(a[0],b[0]),max(a[1],b[1]);x2,y2=min(a[2],b[2]),min(a[3],b[3])
 inter=max(0,x2-x1)*max(0,y2-y1);aa=max(0,a[2]-a[0])*max(0,a[3]-a[1]);bb=max(0,a[2]-a[0])*max(0,a[3]-a[1])
 return inter/(aa+bb-inter) if aa+bb>inter else 0
def match(pred,truth):
 pairs=sorted([(iou(p,g),i,j) for i,p in enumerate(pred) for j,g in enumerate(truth) if iou(p,g)>=.5],reverse=True)
 up,ug=set(),set()
 for _,i,j in pairs:
  if i not in up and j not in ug: up.add(i);ug.add(j)
 return len(up),len(pred)-len(up),len(truth)-len(ug)
ap=argparse.ArgumentParser();ap.add_argument('--input-zip',type=Path,required=True);ap.add_argument('--eval-json',type=Path,default=Path('evaluation/week5_private_eval.json'));ap.add_argument('--results-csv',type=Path,default=Path('evaluation/week5_rtdetr_results.csv'));ap.add_argument('--summary-json',type=Path,default=Path('evaluation/week5_rtdetr_summary.json'));ap.add_argument('--device',default='cpu');args=ap.parse_args()
items=json.loads(args.eval_json.read_text()); assert len(items)==10
device=int(args.device.split(':',1)[1]) if args.device.startswith('cuda:') else (0 if args.device=='cuda' else -1)
if device>=0 and not torch.cuda.is_available(): raise RuntimeError('CUDA not available')
detector=pipeline('object-detection',model='PekingU/rtdetr_r50vd',device=device)
revision=str(getattr(detector.model.config,'_commit_hash','N.V.')); rows=[]; totals=[0,0,0]; times=[]
with ZipFile(args.input_zip) as z:
 records={r['record_id']:r for r in json.loads(z.read('manifest.json'))['records']}
 for item in items:
  rec=records[item['source_record_id']]
  if rec['image_path']!=item['input_reference']: raise ValueError('Manifest path mismatch')
  full=Image.open(BytesIO(z.read(item['input_reference']))).convert('RGB');x0,y0,x1,y1=item['crop_xyxy'];crop=full.crop((x0,y0,x1,y1));w,h=full.size
  truth=[]
  for cls,xc,yc,bw,bh in rec.get('boxes',[]):
   if int(cls)!=0: continue
   bx1=(xc-bw/2)*w;by1=(yc-bh/2)*h;bx2=(xc+bw/2)*w;by2=(yc+bh/2)*h
   ix1=max(bx1,x0);iy1=max(by1,y0);ix2=min(bx2,x1);iy2=min(by2,y1);area=max(0,bx2-bx1)*max(0,by2-by1);inter=max(0,ix2-ix1)*max(0,iy2-iy1)
   if area and inter/area>=.70:truth.append([ix1-x0,iy1-y0,ix2-x0,iy2-y0])
  t=time.perf_counter();outputs=detector(crop,threshold=.25)
  if device>=0:torch.cuda.synchronize()
  ms=(time.perf_counter()-t)*1000;pred=[]
  for out in outputs:
   if str(out['label']).lower()=='car':
    b=out['box'];pred.append([float(b['xmin']),float(b['ymin']),float(b['xmax']),float(b['ymax'])])
  tp,fp,fn=match(pred,truth);totals[0]+=tp;totals[1]+=fp;totals[2]+=fn;times.append(ms)
  rows.append({'candidate':'rtdetr_r50vd','item_id':item['id'],'status':'OK','tp':tp,'fp':fp,'fn':fn,'latency_ms':round(ms,3),'device':args.device,'revision':revision})
p=totals[0]/(totals[0]+totals[1]) if totals[0]+totals[1] else 0;r=totals[0]/(totals[0]+totals[2]) if totals[0]+totals[2] else 0;f=2*p*r/(p+r) if p+r else 0
args.results_csv.parent.mkdir(parents=True,exist_ok=True)
with args.results_csv.open('w',newline='') as s:
 w=csv.DictWriter(s,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'candidate':'rtdetr_r50vd','model_id':'PekingU/rtdetr_r50vd','revision':revision,'planned':10,'attempted':10,'completed':10,'errors':0,'tp':totals[0],'fp':totals[1],'fn':totals[2],'precision':p,'recall':r,'f1':f,'median_latency_ms':sorted(times)[len(times)//2],'device':args.device,'ground_truth_note':'Model-assisted visually reviewed pilot annotations; limited selection evidence.'}
args.summary_json.parent.mkdir(parents=True,exist_ok=True);args.summary_json.write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
