"""Recompute descriptive evidence for the report revision from frozen local inputs.
No transcription, new topic classification, or network requests are performed.
"""
from pathlib import Path
import json, datetime, collections, statistics, hashlib
ROOT = Path(__file__).resolve().parent
D = lambda t: datetime.datetime.fromisoformat(t.replace('Z', '+00:00'))
raw = json.loads((ROOT/'data/radio.json').read_text())
sessions = json.loads((ROOT/'data/summary.json').read_text())
content = json.loads((ROOT/'data/content-analysis-draft.json').read_text())
by_session = {str(s['key']): s for s in sessions}
seen, recordings = set(), []
for r in raw:
    key = (str(r['session_key']), r['recording_url'])
    if key in seen:
        continue
    seen.add(key)
    s = by_session[str(r['session_key'])]
    if D(s['date']) <= D(r['radio_time_utc']) <= D(s['end']):
        recordings.append(r)
usable = [s for s in sessions if s['n'] > 0]
per_session = collections.defaultdict(collections.Counter)
for r in recordings:
    per_session[str(r['session_key'])][r['driver_code']] += 1
pairs = {}
for team, drivers in [('McLaren', ['NOR','PIA']), ('Mercedes', ['HAM','RUS'])]:
    pair_races = [s for s in usable if sum(per_session[str(s['key'])][d] for d in drivers) > 0]
    totals = {d: sum(per_session[str(s['key'])][d] for s in pair_races) for d in drivers}
    comparisons = collections.Counter()
    for s in pair_races:
        a, b = [per_session[str(s['key'])][d] for d in drivers]
        comparisons['first_more' if a>b else 'second_more' if b>a else 'tie'] += 1
    pairs[team] = {'drivers':drivers,'recordings':totals,'first_driver_share':totals[drivers[0]]/sum(totals.values()),'sessions':len(pair_races),'race_comparisons':dict(comparisons),'by_season':{str(y):{d:sum(per_session[str(s['key'])][d] for s in pair_races if s['year']==y) for d in drivers} for y in [2023,2024]}}
# Recompute stages from recording timestamps, independently of the cached totals.
stage_counts = collections.defaultdict(lambda:[0,0,0])
for r in recordings:
    s=by_session[str(r['session_key'])]
    progress=(D(r['radio_time_utc'])-D(s['date'])).total_seconds()/(D(s['end'])-D(s['date'])).total_seconds()
    stage_counts[str(s['key'])][min(2,int(progress*3))] += 1
assert all(stage_counts[str(s['key'])] == s['counts'] for s in usable)
stages={}
for year in [None,2023,2024]:
    ss=[s for s in usable if year is None or s['year']==year]
    pooled=[sum(stage_counts[str(s['key'])][i] for s in ss) for i in range(3)]
    stages[str(year) if year else 'all']={'sessions':len(ss),'recordings':pooled,'shares':[n/sum(pooled) for n in pooled],'median_shares':[statistics.median(s['shares'][i] for s in ss) for i in range(3)],'early_more_than_late':sum(s['counts'][0]>s['counts'][2] for s in ss),'late_more_than_early':sum(s['counts'][2]>s['counts'][0] for s in ss),'early_late_tie':sum(s['counts'][0]==s['counts'][2] for s in ss)}
team_counts = collections.Counter(r['team'] for r in recordings)
top_four = team_counts.most_common(4)
# Recount the saved AI labels; do not infer any new labels.
clips=content['clips'];den=collections.Counter(c['stage'] for c in clips)
topics=[]
for code, definition in content['codebook'].items():
    counts={st:sum(code in c['content_labels'] and c['stage']==st for c in clips) for st in ['early','middle','late']}
    topics.append({'code':code,'label':definition['label'],'counts':counts,'shares':{st:n/den[st] for st,n in counts.items()}})
monaco=next(s for s in sessions if str(s['key'])=='9094')
result={'scope':'Descriptive comparisons under the saved race-time boundaries; no causal or exposure-adjusted inference.', 'raw_records':len(raw),'in_race_recordings':len(recordings),'usable_sessions':len(usable),'top_four_teams':top_four,'top_four_total':sum(n for _,n in top_four),'top_four_share':sum(n for _,n in top_four)/len(recordings),'pairs':pairs,'stages':stages,'monaco':{'all_recording_counts':monaco['counts'],'all_recordings':monaco['n'],'nonempty_transcripts':len(clips),'stage_denominators':dict(den),'topics':topics,'audio_review_status_counts':dict(collections.Counter(c['audio_review_status'] for c in clips))},'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'data').glob('*.json'))}}
(ROOT/'evidence.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k] for k in ['in_race_recordings','top_four_total','top_four_share','pairs','stages']},indent=2))
