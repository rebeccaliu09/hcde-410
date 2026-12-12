"""Optional signal comparison of the 18 strategy-candidate recordings.
This detects review candidates, not semantic correctness or verified duplicate exchanges.
Requires av, numpy, scipy. Audio is external and is not bundled.
"""
from pathlib import Path
import json, hashlib, itertools, difflib, re, argparse
import av
import numpy as np
from scipy.signal import correlate
root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument('--audio-dir',type=Path,default=root/'source-methods/audio');args=parser.parse_args()
data=json.loads((root/'data/content-analysis-draft.json').read_text());manifest=json.loads((root/'data/manifest.json').read_text())
hashes={};exact={}
for c in manifest:
 p=args.audio_dir/(c['clip_id']+'.mp3')
 if not p.exists():continue
 h=hashlib.sha256(p.read_bytes()).hexdigest();hashes[c['clip_id']]=h;exact.setdefault(h,[]).append(c['clip_id'])
selected=[c for c in data['clips'] if 'strategy' in c['content_labels']];signals={}
for c in selected:
 p=args.audio_dir/(c['clip_id']+'.mp3')
 if not p.exists():continue
 resampler=av.AudioResampler(format='fltp',layout='mono',rate=4000);parts=[]
 with av.open(str(p)) as container:
  for frame in container.decode(audio=0):
   parts += [fr.to_ndarray().reshape(-1) for fr in resampler.resample(frame)]
  parts += [fr.to_ndarray().reshape(-1) for fr in resampler.resample(None)]
 a=np.concatenate(parts).astype(np.float64);a-=a.mean();norm=np.linalg.norm(a)
 if norm:signals[c['clip_id']]=a/norm
pairs=[]
normalize=lambda s:' '.join(re.findall('[a-z]+',s.lower()))
for a,b in itertools.combinations(selected,2):
 text_similarity=difflib.SequenceMatcher(None,normalize(a['text_used']),normalize(b['text_used'])).ratio()
 score=None
 if a['clip_id'] in signals and b['clip_id'] in signals:
  score=float(np.max(np.abs(correlate(signals[a['clip_id']],signals[b['clip_id']],mode='full',method='fft'))))
 pairs.append({'a':a['clip_id'],'b':b['clip_id'],'driver_a':a['driver_code'],'driver_b':b['driver_code'],'text_similarity':text_similarity,'maximum_normalized_signal_correlation':score,'same_driver':a['driver_code']==b['driver_code'],'review_candidate':text_similarity>=.8 or (score is not None and score>=.9)})
result={'method':'SHA256 of all available 159 MP3s; absolute maximum full-lag cross-correlation of mean-centered, L2-normalized mono 4 kHz decoded waveforms for the 18 strategy candidates, plus normalized-text SequenceMatcher ratio. No clipping, silence trimming, or word corrections applied. Signal score is an alignment similarity, not a confidence probability. Review-candidate cutoffs were chosen exploratorily (text>=0.8 OR signal>=0.9).','scope':'Candidate duplicates only; not proof of one exchange, not human audio verification. Main results retain all distinct source recording URLs.','audio_files_hashed':len(hashes),'strategy_files_compared':len(signals),'pair_count':len(pairs),'exact_duplicate_groups':[v for v in exact.values() if len(v)>1],'recording_sha256':hashes,'pairs':sorted(pairs,key=lambda x:max(x['text_similarity'],x['maximum_normalized_signal_correlation'] or 0),reverse=True)}
(root/'data/audio-audit.json').write_text(json.dumps(result,indent=2));print('Hashed',len(hashes),'exact duplicate groups',result['exact_duplicate_groups']);print(json.dumps(result['pairs'][:5],indent=2))
