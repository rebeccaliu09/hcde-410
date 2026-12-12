"""Draft English transcripts with faster-whisper; retain raw ASR and review flags."""
import pathlib,json,os,time,importlib.metadata,sys
root=pathlib.Path(__file__).resolve().parent
os.environ['HF_HOME']=str(root.parent/'asr-models'/'hf-cache')
from faster_whisper import WhisperModel
model_name='small.en';start=time.time();print('Loading',model_name,flush=True)
model=WhisperModel(model_name,device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,download_root=str(root.parent/'asr-models'))
print('Model ready in',round(time.time()-start,1),'seconds',flush=True)
(root/'transcripts').mkdir(exist_ok=True)
rows=json.loads((root/'manifest.json').read_text());limit=int(sys.argv[1]) if len(sys.argv)>1 else len(rows)
settings={'model':model_name,'engine':'faster-whisper','engine_version':importlib.metadata.version('faster-whisper'),'language':'en','beam_size':5,'temperature':0,'vad_filter':True,'condition_on_previous_text':False,'compute_type':'int8','cpu_threads':4}
(root/'asr-settings.json').write_text(json.dumps(settings,indent=2))
for i,row in enumerate(rows[:limit],1):
 dest=root/'transcripts'/f'{row["clip_id"]}.json';audio=root/row['audio_file']
 if dest.exists():continue
 if not audio.exists():print('MISSING',row['clip_id'],flush=True);continue
 try:
  tick=time.time();segments,info=model.transcribe(str(audio),language='en',beam_size=5,temperature=0,vad_filter=True,vad_parameters={'min_speech_duration_ms':150,'min_silence_duration_ms':300},condition_on_previous_text=False,word_timestamps=True)
  segs=[]
  for s in segments:
   segs.append({'start':s.start,'end':s.end,'text':s.text,'avg_logprob':s.avg_logprob,'no_speech_prob':s.no_speech_prob,'compression_ratio':s.compression_ratio,'words':[{'word':w.word,'start':w.start,'end':w.end,'probability':w.probability} for w in s.words or []]})
  text=' '.join(s['text'].strip() for s in segs).strip();flags=[]
  if not text:flags.append('empty_transcript')
  if any(s['avg_logprob']<-.7 for s in segs):flags.append('low_model_log_probability')
  if any(s['compression_ratio']>2.4 for s in segs):flags.append('repetitive_output')
  if any(s['no_speech_prob']>.6 for s in segs):flags.append('possible_non_speech')
  result={'clip_id':row['clip_id'],'text_asr':text,'duration':info.duration,'duration_after_vad':info.duration_after_vad,'segments':segs,'review_flags':flags,'human_review_status':'not_reviewed','elapsed_seconds':round(time.time()-tick,3)}
  dest.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(i,'/',limit,row['driver_code'],round(info.duration,1),'s',round(time.time()-tick,1),'sec',repr(text[:160]),'flags',flags,flush=True)
 except Exception as e:print('ERROR',row['clip_id'],type(e).__name__,str(e),flush=True)
print('Finished requested batch',flush=True)
