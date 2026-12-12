"""Exploratory content coding of complete ASR snippets. NOT audio-verified coding."""
import pathlib,json,collections,csv,re
root=pathlib.Path(__file__).resolve().parent;data=json.loads((root/'word-analysis.json').read_text());records=data['clips']
# The editable annotation ledger is the input; regenerating outputs preserves edits.
# Initial labels were assigned by reading complete ASR snippets, without audio review.
with (root/'content-annotations.csv').open(newline='') as f:
 ledger=list(csv.DictReader(f))
annotations={row['clip_id']:row for row in ledger}
assert len(annotations)==len(ledger), 'Duplicate annotation IDs'
assert set(annotations)=={c['clip_id'] for c in records if c['included']}, 'Annotation IDs must match included transcripts'
codebook={
 'car_state':{'label':'Car / tyre state & adjustments','include':'Explicit discussion of graining, punctures, damage, brakes, balance, temperatures, car handling or vehicle-setting adjustments. Can refer to own or another car.','exclude':'A bare direction such as front/left without an interpretable vehicle-state context; tyre type mentioned solely as a pit-choice decision.'},
 'weather':{'label':'Weather / track conditions','include':'Rain, wind, forecast, explicit dry/wet or slippery track conditions.','exclude':'An isolated heavy/light or misheard word with no clear weather subject; wet-tyre choice alone without describing conditions.'},
 'strategy':{'label':'Strategy / pit decisions','include':'Explicit pit/box/stay-out decisions, tyre-choice decisions, Plan B or readiness to change tyre type.','exclude':'Uninterpretable text containing only the isolated word box; generic push instructions.'},
 'traffic':{'label':'Traffic / pace / positioning','include':'Gaps, lap-time comparisons, passing or blocking, pace instructions, car-order coordination and close racing.','exclude':'Generic encouragement with no clear pace or position context.'},
 'rules_incidents':{'label':'Incidents / flags / rules','include':'Debris, contact or wall encounters, flags, track-limit warnings, investigations and penalties.','exclude':'Generic advice to be careful at a corner without an identifiable incident/rule context.'},
 'other':{'label':'Other / insufficient context','include':'No sufficiently clear topic in the ASR snippet, generic acknowledgements/encouragement or substantial ambiguity.','exclude':'Do not infer a technical topic solely from one isolated or potentially misrecognized word.'}
}
annot=[]
for idx,c in enumerate(records,1):
 if not c['included']:continue
 a=annotations[c['clip_id']]
 labels=[k.strip() for k in a['content_labels'].split(';') if k.strip()]
 assert labels and all(k in codebook for k in labels), 'Unknown or missing label'
 assert len(set(labels))==len(labels), 'Duplicate label'
 assert 'other' not in labels or labels==['other'], 'Other cannot overlap a specific topic'
 annot.append({**c,'manifest_index':idx,'content_labels':labels,'annotation_source':'Assistant interpretation of the complete unverified ASR snippet','audio_review_status':a['audio_review_status'],'coding_status':a['coding_status'],'coding_note':a['coding_note']})
assert len(annot)==149
stages=['early','middle','late'];denom=collections.Counter(c['stage'] for c in annot)
summary=[]
for k,b in codebook.items():
 cs=[c for c in annot if k in c['content_labels']];stage_counts={s:sum(c['stage']==s for c in cs) for s in stages}
 summary.append({'code':k,'label':b['label'],'clips':len(cs),'clip_share':len(cs)/149,'stage_counts':stage_counts,'stage_shares':{s:stage_counts[s]/denom[s] for s in stages},'clip_ids':[c['clip_id'] for c in cs]})
# A declared domain-vocabulary list, not a general-purpose most-frequent-word ranking.
terms=[('front left',[r'front left',r'front to left']),('graining',[r'graining',r'grained']),('brakes / braking',[r'brake',r'brakes',r'braking']),('damage',[r'damage']),('rain / raining',[r'rain',r'raining']),('forecast',[r'forecast']),('wind',[r'wind']),('box / pit calls',[r'box',r'pit',r'pitted',r'pitting']),('stay out',[r'stay out']),('full wets',[r'full wets']),('lap time',[r'lap time']),('track limits',[r'track limits']),('yellow flag',[r'yellow flag']),('blue flag',[r'blue flag',r'blue flags']),('debris',[r'debris']),('time penalty',[r'time penalty'])]
termstats=[]
for name,aliases in terms:
 cs=[];uses=0
 for c in annot:
  if c['content_labels']==['other']:continue
  t=c['text_used'].lower();t=re.sub('[^a-z ]',' ',t);t=' '.join(t.split());n=sum(len(re.findall(r'\b'+p+r'\b',t)) for p in aliases)
  if n:cs.append(c['clip_id']);uses+=n
 termstats.append({'term':name,'uses':uses,'clips':len(cs),'aliases':aliases,'clip_ids':cs})
termstats.sort(key=lambda t:(-t['clips'],t['term']))
result={'status':'Exploratory draft coding of ASR text; zero audio-verified labels','clips':annot,'codebook':codebook,'topics':summary,'stage_denominators':dict(denom),'terms':termstats,'method':'Multi-label clip-level interpretation of complete ASR snippets. Topic proportions can overlap. Domain-term counts use a declared dictionary only in snippets not coded Other/insufficient context; they are not an unrestricted word-frequency ranking. All labels need listening review.'}
(root/'content-analysis-draft.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));(root/'content-codebook.json').write_text(json.dumps(codebook,indent=2))
with (root/'content-coding-draft.csv').open('w') as f:
 fields=['clip_id','manifest_index','stage','driver_name','text_used','content_labels','coding_note','coding_status','audio_review_status','recording_url'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for c in annot:w.writerow({k:(';'.join(c[k]) if k=='content_labels' else c[k]) for k in fields})
with (root/'f1-domain-terms.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=['term','uses','clips','aliases']);w.writeheader();w.writerows({k:(';'.join(t[k]) if k=='aliases' else t[k]) for k in w.fieldnames} for t in termstats)
print('Topic counts (overlapping; ASR coding draft):')
for t in summary:print(t['label'],t['clips'],t['stage_counts'])
print('Domain terms:',[(t['term'],t['clips']) for t in termstats])
