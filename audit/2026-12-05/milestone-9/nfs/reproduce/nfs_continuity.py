from pathlib import Path
import json
r=Path('/repos/azuracast-bsd/audit/2026-12-05/milestone-9/nfs/recovery');report={}
for name in ['a-mp3','a-hls','b-mp3','b-hls']:
 events=json.loads((r/(name+'-arrival.json')).read_text());silent=maximum=0
 for e in events:
  silent=silent+e['samples']/8000 if e['rms']<50 else 0;maximum=max(maximum,silent)
 restarts=json.loads((r/(name+'-decoder-restarts.json')).read_text());report[name]={'decoded_seconds':sum(e['samples'] for e in events)/8000,'maximum_silent_decoded_seconds_rms_below_50':maximum,'decoder_restart_log':restarts,'frequency_counts':{str(f):sum(e.get('frequency')==f for e in events) for f in [330,440,550,660,770,880,990]},'interpretation':'decoded sample continuity only; HLS burst arrival is not acoustic elapsed time; station A fallback/absence periods are expected while storage is unavailable'}
(r/'decoded-continuity.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
