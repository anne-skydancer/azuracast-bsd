"""Preview, receive and byte-verify the committed authoritative M8 delta."""
from pathlib import Path
import subprocess,json,hashlib,datetime,shlex,sys
work=Path(__file__).resolve().parent;mirror=Path('C:/Users/annes/source/repos/azuracast-bsd');base='2db822bea9019675ea01cee9218706773750d9df';branch='milestone8/durable-feedback-reconciliation'
def run(args,**kw):return subprocess.check_output(args,text=True,**kw)
assert run(['git','-C',str(mirror),'status','--porcelain'])=='','Mirror must be clean'
code="""from pathlib import Path
import subprocess,json,hashlib
r=Path('/repos/azuracast-bsd');head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip();paths=subprocess.check_output(['git','diff','--name-only','2db822bea',head],cwd=r,text=True).splitlines();deleted=subprocess.check_output(['git','diff','--diff-filter=D','--name-only','2db822bea',head],cwd=r,text=True).splitlines();assert not deleted;print(json.dumps({'head':head,'status':subprocess.check_output(['git','status','--short'],cwd=r,text=True),'files':{p:hashlib.sha256((r/p).read_bytes()).hexdigest() for p in paths}}))
"""
native=json.loads(run(['ssh','bsdbuild','python3.12 -c '+shlex.quote(code)]));assert native['status']==' M tests/Broadcast/.gitignore\n',native['status'];assert 'tests/Broadcast/.gitignore' not in native['files']
assert not any(p.startswith(('audit/2026-12-03/','audit/2026-12-04/','audit/2026-12-05/milestone-6/','audit/2026-12-05/milestone-7/','tests/AudioTiming/','tests/Broadcast/','tests/Application/','tests/ApplicationBroadcast/','tests/ApplicationWorkflows/','tests/ApplicationLifecycle/','tests/Functional/','tests/Unit/','tests/Storage/')) for p in native['files'])
filelist=work/'8-mirror-files.txt';filelist.write_bytes(('\n'.join(native['files'])+'\n').encode());(work/'8-source-manifest.json').write_text(json.dumps(native,indent=2)+'\n')
wsl_file='/mnt/c/Users/annes/OneDrive/Documents/ChatGPT/Azuracast revamp/work/8-mirror-files.txt'
rsync=['wsl.exe','-d','archlinux','--','rsync','-rltv','--blocking-io','--itemize-changes','--files-from='+wsl_file,'-e','/mnt/c/Windows/System32/OpenSSH/ssh.exe','bsdbuild:/repos/azuracast-bsd/','/mnt/c/Users/annes/source/repos/azuracast-bsd/']
preview=run(rsync[:7]+['--dry-run']+rsync[7:]);(work/'8-sync-preview.txt').write_text(preview)
assert '*deleting' not in preview
allowed=set(native['files'])
for p in native['files']:
 for parent in Path(p).parents:
  if str(parent)!='.':allowed.add(parent.as_posix()+'/')
for line in preview.splitlines():
 if len(line)>12 and line[0] in '<>c.h*' and line[11]==' ':assert line[12:].strip() in allowed,line
print('PREVIEW VERIFIED',len(native['files']),'files',flush=True)
if '--preview-only' in sys.argv:
 print('AUTHORITATIVE HEAD',native['head']);raise SystemExit(0)
subprocess.run(['git','-C',str(mirror),'-c','core.sshCommand=C:/Windows/System32/OpenSSH/ssh.exe','fetch','bsdbuild:/repos/azuracast-bsd',branch],check=True)
assert run(['git','-C',str(mirror),'rev-parse','FETCH_HEAD']).strip()==native['head']
exists=subprocess.run(['git','-C',str(mirror),'show-ref','--verify','--quiet','refs/heads/'+branch]).returncode==0
if exists:
 subprocess.run(['git','-C',str(mirror),'switch',branch],check=True);subprocess.run(['git','-C',str(mirror),'merge','--ff-only','FETCH_HEAD'],check=True)
else:subprocess.run(['git','-C',str(mirror),'switch','-c',branch,'FETCH_HEAD'],check=True)
applied=run(rsync);(work/'8-sync-applied.txt').write_text(applied)
mismatch=[p for p,h in native['files'].items() if hashlib.sha256((mirror/p).read_bytes()).hexdigest()!=h];assert not mismatch,mismatch
status=run(['git','-C',str(mirror),'status','--porcelain']);assert not status,status
protected=['audit/2026-12-04','tests/Application','tests/ApplicationLifecycle','tests/Functional','tests/Unit','tests/Storage','composer.lock','engine/Cargo.lock','audit/2026-12-03','audit/2026-12-04/milestone-5a','audit/2026-12-04/milestone-5b','audit/2026-12-04/milestone-5c','audit/2026-12-04/milestone-5d','tests/Broadcast','tests/ApplicationBroadcast','tests/ApplicationWorkflows','composer.json','engine/Cargo.toml','package.json','package-lock.json','audit/2026-12-05/milestone-6','audit/2026-12-05/milestone-7','tests/AudioTiming'];assert not run(['git','-C',str(mirror),'diff',base,'HEAD','--',*protected])
result={'verified_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'authoritative_source':'FreeBSD bsdbuild:/repos/azuracast-bsd','receiving_mirror':str(mirror),'source_and_mirror_revision':native['head'],'preview_file':'8-sync-preview.txt','applied_file':'8-sync-applied.txt','preview_authorized_files':len(native['files']),'sha256_verified_files':len(native['files']),'sha256_mismatches':mismatch,'windows_status':status,'native_status':native['status'],'accepted_trees_unchanged':True,'preexisting_native_line_ending_difference_preserved':True,'next_engineering_milestone_started':False,'pushed':False};(work/'8-mirror-verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))



