"""Traceable draft word frequencies. No transcript is declared human reviewed by this script."""
import pathlib,json,csv,re,collections,random,hashlib
root=pathlib.Path(__file__).resolve().parent
rules=json.loads((root/'cleaning_rules.json').read_text());stop=set(rules['function_stopwords']);norm=rules['normalization'];expand=rules['contraction_expansion']
def tokenize(text):
 t=text.lower().replace('’',"'")
 t=re.sub(r'\b[a-z]*\*+[a-z]*\b',' ',t)
 for a,b in expand.items():t=re.sub(r"(?<![a-z])"+re.escape(a)+r"(?![a-z])",b,t)
 return [norm.get(x,x) for x in re.findall(r"[a-z]+(?:'[a-z]+)?",t)]
def clean(text):return [x for x in tokenize(text) if x not in stop and len(x)>1]
manifest=json.loads((root/'manifest.json').read_text());reviews={}
p=root/'manual_review.csv'
if p.exists():reviews={r['clip_id']:r for r in csv.DictReader(p.open())}
records=[];freq=collections.Counter();coverage=collections.Counter();raw=collections.Counter();stage_freq={s:collections.Counter() for s in ['early','middle','late']};examples=collections.defaultdict(list)
for r in manifest:
 p=root/'transcripts'/f'{r["clip_id"]}.json'
 if not p.exists():records.append({**r,'asr_status':'missing','included':False});continue
 a=json.loads(p.read_text());review=reviews.get(r['clip_id'],{});status=review.get('review_status','not_reviewed');text=review.get('corrected_text','') if status=='approved' else a['text_asr']
 # An approved empty string explicitly marks no usable speech; it is not replaced by ASR.
 flags=a['review_flags'];excluded=not text.strip() or status=='exclude' or (status!='approved' and any(x in rules['automatic_exclusion_flags'] for x in flags));tokens=clean(text)
 rec={**r,'duration':a['duration'],'text_asr':a['text_asr'],'text_used':text,'review_status':status,'asr_flags':flags,'included':not excluded,'tokens':tokens,'asr_status':'complete'};records.append(rec)
 if excluded:continue
 raw.update(tokenize(text));freq.update(tokens);coverage.update(set(tokens));stage_freq[r['stage']].update(tokens)
 for w in set(tokens):examples[w].append(r['clip_id'])
# All rankings deterministic. Word cloud is decorative; exact counts remain in tables.
words=[{'word':w,'count':n,'clip_count':coverage[w],'early':stage_freq['early'][w],'middle':stage_freq['middle'][w],'late':stage_freq['late'][w],'clip_ids':examples[w]} for w,n in sorted(freq.items(),key=lambda z:(-z[1],z[0]))]
summary={'race':'Monaco 2023','manifest_clips':len(manifest),'transcribed_clips':sum(r['asr_status']=='complete' for r in records),'included_clips':sum(r['included'] for r in records),'excluded_or_missing_clips':sum(not r['included'] for r in records),'human_approved_clips':sum(r.get('review_status')=='approved' for r in records),'flagged_clips':sum(bool(r.get('asr_flags')) for r in records),'raw_tokens':sum(raw.values()),'filtered_tokens':sum(freq.values()),'unique_filtered_words':len(freq),'audio_minutes':round(sum(r.get('duration',0) for r in records)/60,2),'stage_clips':dict(collections.Counter(r['stage'] for r in records if r['included'])),'status':'ASR draft; listening review pending','top_words':words[:20]}
(root/'word-analysis.json').write_text(json.dumps({'summary':summary,'words':words,'clips':records,'rules':rules},ensure_ascii=False,indent=2))
with (root/'word-frequency.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=['word','count','clip_count','early','middle','late']);w.writeheader();w.writerows({k:r[k] for k in w.fieldnames} for r in words)
with (root/'transcripts.csv').open('w') as f:
 fields=['clip_id','driver_name','team','stage','radio_time_utc','duration','text_asr','text_used','review_status','asr_flags','included','recording_url'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for r in records:w.writerow({k:(';'.join(r[k]) if k=='asr_flags' else r.get(k,'')) for k in fields})
if not (root/'manual_review.csv').exists():
 with (root/'manual_review.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=['clip_id','review_status','corrected_text','notes']);w.writeheader();w.writerows({'clip_id':r['clip_id'],'review_status':'not_reviewed','corrected_text':'','notes':''} for r in manifest)
# Reproducible initial listening sample: five clips per stage, selected independently of word ranking.
rng=random.Random(410);sample=[]
for stage in ['early','middle','late']:
 rs=[r for r in records if r['stage']==stage and r['asr_status']=='complete'];sample+=rng.sample(rs,min(5,len(rs)))
(root/'listening-sample.json').write_text(json.dumps([r['clip_id'] for r in sample],indent=2))
print(json.dumps({k:v for k,v in summary.items() if k!='top_words'},indent=2));print('TOP WORDS',[(x['word'],x['count'],x['clip_count']) for x in words[:20]])
