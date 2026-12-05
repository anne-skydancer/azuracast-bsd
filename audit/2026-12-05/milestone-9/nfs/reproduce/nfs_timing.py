from pathlib import Path
import json
r=Path('/repos/azuracast-bsd/audit/2026-12-05/milestone-9/nfs/recovery');snap=json.loads((r/'nfs-snapshots.json').read_text());events=[json.loads(s) for s in (r/'gateway-events.jsonl').read_text().splitlines()];out=[]
for phase in snap:
 if phase['phase'].startswith('REMOUNT'):
  at=phase['observed_at'];rows=[]
  for e in events:
   if at-10<=e['start']<=at+60 and e['path'].endswith(('/cp','/nextsong')):
    rows.append({'relative_start_seconds':round(e['start']-at,3),'duration_seconds':round(e['end']-e['start'],3),'action':e['path'].rsplit('/',1)[-1],'status':e.get('status'),'uri':e.get('response',{}).get('uri'),'request_uri':(e.get('request')or{}).get('uri')})
  out.append({'phase':phase['phase'],'events':rows})
(r/'recovery-callback-timing.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
