"""Build an auditable Monaco in-race manifest and download each source recording."""
import pathlib,json,csv,datetime,hashlib,urllib.request,time,concurrent.futures
root=pathlib.Path(__file__).resolve().parent;src=root/'source' if (root/'source'/'radio.json').exists() else root.parent/'f1-overview'
rows=json.loads((src/'radio.json').read_text());s=next(x for x in json.loads((src/'summary.json').read_text()) if x['year']==2023 and x['name'].startswith('Monaco'))
D=lambda t:datetime.datetime.fromisoformat(t.replace('Z','+00:00'));a,b=D(s['date']),D(s['end']);out=[];seen=set()
for r in rows:
 if r['session_key']!=s['key'] or r['recording_url'] in seen:continue
 seen.add(r['recording_url']);t=D(r['radio_time_utc'])
 if not a<=t<=b:continue
 p=(t-a).total_seconds()/(b-a).total_seconds();id=hashlib.sha256(r['recording_url'].encode()).hexdigest()[:12]
 out.append({**r,'clip_id':id,'race_progress':p,'stage':['early','middle','late'][min(2,int(p*3))],'audio_file':'audio/'+id+'.mp3'})
out.sort(key=lambda x:(x['radio_time_utc'],x['driver_number']));assert len(out)==159
(root/'manifest.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));(root/'race-boundaries.json').write_text(json.dumps(s,indent=2))
with (root/'manifest.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
def download(r):
 p=root/r['audio_file']
 if p.exists() and p.stat().st_size>1000:return {'clip_id':r['clip_id'],'status':'cached','bytes':p.stat().st_size}
 for attempt in range(3):
  try:
   with urllib.request.urlopen(r['recording_url'],timeout=30) as resp:data=resp.read()
   if len(data)<1000:raise ValueError('Unexpectedly short audio')
   p.write_bytes(data);return {'clip_id':r['clip_id'],'status':'downloaded','bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
  except Exception as e:
   if attempt==2:return {'clip_id':r['clip_id'],'status':'failed','error':str(e)}
   time.sleep(attempt+1)
(root/'audio').mkdir(exist_ok=True)
logs=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 for i,item in enumerate(pool.map(download,out),1):
  logs.append(item)
  if i%20==0 or i==len(out):print('Audio files',i,'/',len(out),'failures',sum(x['status']=='failed' for x in logs),flush=True)
(root/'download-log.json').write_text(json.dumps(logs,indent=2));print('Finished downloads; bytes',sum(x.get('bytes',0) for x in logs),flush=True)
