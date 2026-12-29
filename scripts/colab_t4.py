"""Run this cell in a T4 Colab notebook using the prepared five-image ZIP."""
import torch,transformers,platform,hashlib,json,time,io,zipfile,datetime
from PIL import Image
from google.colab import files
from pathlib import Path
assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name()
rev='df939e661d8c52e80608d1ec566561aabd25a4e7'
det=transformers.pipeline('object-detection',model='PekingU/rtdetr_r50vd',revision=rev,device=0,trust_remote_code=False)
assert det.model.device.type=='cuda'
_ = det(Image.new('RGB',(520,1015)),threshold=.25)
torch.cuda.synchronize()
print('GPU ready',torch.cuda.get_device_name())
up=files.upload()
z=zipfile.ZipFile(io.BytesIO(next(iter(up.values()))))
spec=z.read('cases.json')
assert hashlib.sha256(spec).hexdigest()=='701bd1a0494cfc01ac68696fbd5e77313866c59afec19f16e576c768f0f34a03'
rows=[]
for x in json.loads(spec):
    data=z.read(x['image']+'.jpg')
    assert hashlib.sha256(data).hexdigest()==x['image']
    crop=Image.open(io.BytesIO(data)).convert('RGB').crop(x['crop'])
    torch.cuda.synchronize()
    start=time.perf_counter()
    result=det(crop,threshold=.25)
    torch.cuda.synchronize()
    ms=1000*(time.perf_counter()-start)
    boxes=[[float(o['box'][k]) for k in ('xmin','ymin','xmax','ymax')] for o in result if o['label'].lower()=='car']
    rows.append(dict(id=x['id'],ms=ms,boxes=boxes))
p=Path('smartpark_t4_private.json')
p.write_text(json.dumps(dict(gpu=torch.cuda.get_device_name(),revision=rev,python=platform.python_version(),torch=torch.__version__,transformers=transformers.__version__,date=str(datetime.datetime.now(datetime.timezone.utc)),rows=rows)))
print('DONE',len(rows),hashlib.sha256(p.read_bytes()).hexdigest())
files.download(str(p))
