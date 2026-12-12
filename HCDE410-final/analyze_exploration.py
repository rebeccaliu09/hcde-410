"""Recount saved broad labels, exploratory strategy subtypes and sensitivity views.
The input CSV contains assistant judgments, not machine-inferred ground truth.
"""
from pathlib import Path
import json,csv,collections,datetime,hashlib,itertools
ROOT=Path(__file__).resolve().parent
STAGES=['early','middle','late']
FOCUS=['Mercedes','McLaren','Ferrari','Red Bull Racing']
def analyze():
 data=json.loads((ROOT/'data/content-analysis-draft.json').read_text());clips=data['clips'];manifest=json.loads((ROOT/'data/manifest.json').read_text());book=json.loads((ROOT/'strategy-subtype-codebook.json').read_text());audit=json.loads((ROOT/'data/audio-audit.json').read_text())
 with (ROOT/'strategy-subtype-annotations.csv').open(newline='') as f:ledger=list(csv.DictReader(f))
 annot={a['clip_id']:a for a in ledger};assert len(annot)==len(ledger)
 ids={c['clip_id'] for c in clips};assert len(ids)==len(clips)
 assert set(annot)=={c['clip_id'] for c in clips if 'strategy' in c['content_labels']},'Subtype ledger must cover exactly the saved strategy candidates.'
 for c in clips:
  a=annot.get(c['clip_id']);c['strategy_subtypes']=a['subtypes'].split(';') if a else [];c['explicit_decision_discussion']=(a['explicit_decision_discussion']=='true') if a else None;c['subtype_evidence']=a['evidence_span'] if a else '';c['subtype_rationale']=a['rationale'] if a else ''
  if a:
   assert a['evidence_span'] in c['text_used']
   assert all(k in book['subtypes'] for k in c['strategy_subtypes'])
   assert a['audio_review_status']=='not_reviewed'
 den=collections.Counter(c['stage'] for c in clips);topics=list(data['codebook']);strategy=[c for c in clips if c['clip_id'] in annot]
 stage_detail=[]
 for stage in STAGES:
  cs=[c for c in strategy if c['stage']==stage];dec=[c for c in cs if c['explicit_decision_discussion']]
  stage_detail.append({'stage':stage,'all_recordings':sum(c['stage']==stage for c in manifest),'nonempty_transcripts':den[stage],'strategy_candidates':len(cs),'broad_share':len(cs)/den[stage],'drivers':dict(collections.Counter(c['driver_code'] for c in cs)),'unique_drivers':len({c['driver_code'] for c in cs}),'explicit_decision_count':len(dec),'explicit_decision_share':len(dec)/den[stage],'explicit_decision_drivers':len({c['driver_code'] for c in dec}),'subtypes':{k:sum(k in c['strategy_subtypes'] for c in cs) for k in book['subtypes']}})
 # Include all ten teams to make the four-team focus transparent.
 teams=FOCUS+sorted({c['team'] for c in clips}-set(FOCUS),key=lambda t:(-sum(c['team']==t for c in clips),t))
 team_topics=[];team_stage=[]
 for team in teams:
  cs=[c for c in clips if c['team']==team];n=len(cs);counts={k:sum(k in c['content_labels'] for c in cs) for k in topics};decision=sum(c['explicit_decision_discussion'] is True for c in cs)
  team_topics.append({'team':team,'focus':team in FOCUS,'nonempty_transcripts':n,'all_recordings':sum(c['team']==team for c in manifest),'topic_counts':counts,'topic_shares':{k:v/n for k,v in counts.items()},'explicit_decision_count':decision,'explicit_decision_share':decision/n})
  for stage in STAGES:
   ss=[c for c in cs if c['stage']==stage];ns=len(ss);nt=sum('strategy' in c['content_labels'] for c in ss)
   team_stage.append({'team':team,'stage':stage,'nonempty_transcripts':ns,'strategy_candidates':nt,'share':nt/ns if ns else None,'explicit_decision_count':sum(c['explicit_decision_discussion'] is True for c in ss)})
 # Identical MP3 bytes are a stronger check than transcript similarity. Check effect on the text cohort.
 exact_groups=audit['exact_duplicate_groups'];retained_duplicate_groups=[[cid for cid in group if cid in ids] for group in exact_groups];retained_duplicate_groups=[g for g in retained_duplicate_groups if len(g)>1]
 # Text similarity does not justify deleting records. A deliberately hypothetical one-record exclusion is a stress test only.
 pair=next(p for p in audit['pairs'] if {p['a'],p['b']}=={'3d84d96346a6','5fd7887fae89'})
 remove_id='5fd7887fae89';hyp=[c for c in clips if c['clip_id']!=remove_id];sensitivity=[]
 for stage in STAGES:
  cs=[c for c in hyp if c['stage']==stage];n=len(cs);b=sum('strategy' in c['content_labels'] for c in cs);x=sum(c['explicit_decision_discussion'] is True for c in cs)
  sensitivity.append({'stage':stage,'denominator':n,'broad_count':b,'broad_share':b/n,'explicit_decision_count':x,'explicit_decision_share':x/n})
 result={'status':'Exploratory interpretation of unverified ASR and saved AI topic labels; no human audio review.','scope':'Monaco 2023 only. Subtypes audit only the 18 existing strategy candidates; no exhaustive recoding or false-negative assessment of the other snippets.','stages':stage_detail,'teams':team_topics,'team_stage_strategy':team_stage,'clips':clips,'topic_codebook':data['codebook'],'subtype_codebook':book,'audio_audit':audit,'exact_duplicate_groups_retained_in_text_cohort':retained_duplicate_groups,'similar_strategy_pair':pair,'hypothetical_exclusion':{'excluded_clip_id':remove_id,'reason':'One of two text-similar Sainz-associated calls; this is NOT a verified duplicate and both are retained in the primary analysis.','stages':sensitivity},'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'data').glob('*.json'))}}
 (ROOT/'exploration-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
 for name,rows,fields in [('strategy-stage-detail.csv',stage_detail,['stage','all_recordings','nonempty_transcripts','strategy_candidates','broad_share','unique_drivers','explicit_decision_count','explicit_decision_share','explicit_decision_drivers']),('team-stage-strategy.csv',team_stage,list(team_stage[0]))]:
  with (ROOT/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in rows)
 with (ROOT/'team-topic-comparison.csv').open('w',newline='') as f:
  fields=['team','nonempty_transcripts','topic','count','share'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for t in team_topics:
   for k in topics:w.writerow({'team':t['team'],'nonempty_transcripts':t['nonempty_transcripts'],'topic':k,'count':t['topic_counts'][k],'share':t['topic_shares'][k]})
 print('Baseline candidates:',[(s['stage'],s['strategy_candidates'],s['nonempty_transcripts']) for s in stage_detail])
 print('Explicit-decision sensitivity:',[(s['stage'],s['explicit_decision_count'],s['nonempty_transcripts']) for s in stage_detail])
 print('Subtype counts:',[(s['stage'],s['subtypes']) for s in stage_detail])
 print('Exact duplicate audio groups:',len(exact_groups),'; retained duplicate groups in 149-text cohort:',len(retained_duplicate_groups))
 print('Text-similar Sainz pair: text score',round(pair['text_similarity'],3),'; signal score',round(pair['maximum_normalized_signal_correlation'],3),'; both retained')
 return result
if __name__=='__main__':analyze()
