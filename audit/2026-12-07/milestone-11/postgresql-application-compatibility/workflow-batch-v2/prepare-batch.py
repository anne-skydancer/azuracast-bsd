from pathlib import Path
import json,hashlib,subprocess,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';b=r/'build/qualification/m11-pg-application';out=r/'audit/2026-12-07/milestone-11/postgresql-application-compatibility/workflow-batch-v2';out.mkdir(parents=True,exist_ok=True)
driver=(b/'run-workflows-v2.sh').read_text();php=(b/'workflows-v2.php').read_text();helper=(b/'resume-backup-directory.sh').read_text()
needle='# Keep original runner and assertions intact; use a fixed upgrade-only selection.';start=helper.index(needle);end=helper.index('ps -axo pid,uid,comm >"$work/processes-before.txt"',start)
replacement=''
for name,text,delimiter in [('run-workflows-v2.sh',driver,'WORKFLOW_RUNNER'),('workflows-v2.php',php,'WORKFLOW_PHP')]:
 assert delimiter not in text
 digest=hashlib.sha256(text.encode()).hexdigest()
 replacement+='''if [ -e "$inputs/NAME" ] || [ -L "$inputs/NAME" ]; then
 [ -f "$inputs/NAME" ] && [ ! -L "$inputs/NAME" ] && [ "$(sha256 -q "$inputs/NAME")" = DIGEST ] || die 'Unexpected existing workflow fixture.'
else
 install -o root -g wheel -m 0644 /dev/null "$inputs/NAME"
 cat >"$inputs/NAME" <<'DELIMITER'
TEXTDELIMITER
fi
[ "$(sha256 -q "$inputs/NAME")" = DIGEST ] || die 'Workflow fixture hash mismatch.'
'''.replace('NAME',name).replace('DIGEST',digest).replace('DELIMITER',delimiter).replace('TEXT',text)
helper=helper[:start]+replacement+helper[end:]
helper=helper.replace('"$M11_INPUTS/run-upgrade-installed.sh" "$M11_INPUTS" "$M11_HOME"','"$M11_INPUTS/run-workflows-v2.sh" "$M11_INPUTS" "$M11_HOME"')
helper=helper.replace('upgrade_application_phase_exit_status=%s','workflow_application_phase_exit_status=%s').replace('queue_feedback_reconciliation_phase=NOT_RUN','workflow_assertions=SEE_UNPRIVILEGED_RESULTS')
helper=helper.replace('Administrator-only standard backup prerequisite and installed upgrade-only resume.','Administrator-only installed queue/feedback/restart/setup-recovery qualification.')
helper=helper.replace('umask 077','[ ! -e "$home/run.Jr2fQsjj/cluster/postmaster.pid" ] || die \'Original failed checkpoint is not stopped.\'\numask 077',1)
target=b/'administrator-workflows-v2.sh';target.write_text(helper)
checks={}
for name in ['administrator-workflows-v2.sh','run-workflows-v2.sh']:
 p=subprocess.run(['/bin/sh','-n',str(b/name)],capture_output=True,text=True);assert p.returncode==0,(p.stdout,p.stderr);checks[name]={'syntax_exit':0}
tool=c.parent/'milestone6/profile/bin/php';p=subprocess.run([tool,'-l',str(b/'workflows-v2.php')],capture_output=True,text=True);assert p.returncode==0;checks['php_syntax']={'exit':p.returncode,'stdout':p.stdout}
p=subprocess.run(['/bin/sh',str(target),'run'],capture_output=True,text=True);assert p.returncode==1 and 'Administrator execution is required.' in p.stderr;checks['unprivileged_administrator_denied']=True
p=subprocess.run([tool,str(b/'workflows-v2.php')],capture_output=True,text=True);assert p.returncode!=0 and 'unprivileged installed qualification fixture' in p.stdout+p.stderr;checks['wrong_jail_php_denied']=True
# Validate the existing feedback protocol's frame/identity contract without any DB connection.
stage=Path(json.loads((a/'installed-phase1-attempt1/review.json').read_text())['local_precheck_fixture'])/'application'
code='''$root=$argv[1];$l=require $root.'/vendor/autoload.php';$l->addPsr4('App\\\\',$root.'/backend/src/',true);$nonce=str_repeat('a',32);$i='v1.1700000000000.'.$nonce;$id=$i.'.1';if(App\\Radio\\PlaybackReporting::identity($id,$i)!==1){throw new RuntimeException('Identity');}$p=['version'=>2,'source'=>'autodj','kind'=>'completed','sample_rate'=>44100,'occurrence_id'=>$i.':1','output_frame'=>176400,'position_frames'=>176400,'cue_in_frames'=>0,'observed_at_ms'=>1700000000100,'duration_frames'=>176400];$m=new ReflectionMethod(App\\Radio\\Backend\\Command\\FeedbackCommand::class,'validateNativePosition');$m->invoke(null,$p,$i);$p['position_frames']=176401;$denied=false;try{$m->invoke(null,$p,$i);}catch(RuntimeException){$denied=true;}if(!$denied){throw new RuntimeException('Invalid endpoint accepted');}echo "PASS current protocol identity and native frame shape; invalid endpoint denied; no database connection\\n";'''
p=subprocess.run([tool,'-r',code,str(stage)],capture_output=True,text=True);assert p.returncode==0,(p.stdout,p.stderr);checks['native_protocol_smoke']={'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
result={'administrator_script':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'workflow_php_sha256':hashlib.sha256(php.encode()).hexdigest(),'runner_sha256':hashlib.sha256(driver.encode()).hexdigest(),'checks':checks,'installed_execution':False,'packages_reinstalled':False,'services_enabled':False,'scope':['actual scheduler queue persistence and separate-process claim concurrency','duplicate claims, rolled-back claim and valid retry','separate-process concurrent feedback and replay, conflict/foreign-ID rejection','expired feedback and bounded current-protocol reconciliation','native azuractl database readiness/negative probes','owned PostgreSQL interruption/restart and logical state persistence','clone of actual earlier failed setup checkpoint; real setup/migration recovery; original byte hashes preserved'],'limits':['application command boundary, not HTTP middleware or actual decoded playback','private local-trust sockets; does not qualify SCRAM password authentication','fresh PHP process after restart, not an automatic in-process transaction retry implementation','logical replay comparisons allow legitimate retention-clock advancement; denied mutations include cutoff checks','native bootstrap/service/boot/security/performance gates remain separate']}
(out/'inputs-and-checks.json').write_text(json.dumps(result,indent=2)+'\n')
(out/'README.md').write_text('''# Installed PostgreSQL workflow qualification batch — prepared, not executed

Initial fresh20/upgrade22 assertion phases have passed. This batch uses the same75 installed packages, m11pgqual fixture identity and immutable application code/fresh vendor. It adds fixed test scripts only to the dedicated qualification input. No package install, service enablement, production database or native bootstrap binding is involved.

## Intended assertions

The actual scheduler generates PostgreSQL queue rows from synthetic station/media/playlist fixtures. Separate PHP processes synchronize at barriers and invoke the real next-song command. Tests assert distinct and identical concurrent claim behavior, persistent claim replay, required transaction context, rollback and valid retry. Two station libraries remain independent.

Real current-protocol feedback commands exercise concurrent identical delivery, replay in a new PHP process, event-ID payload conflict, foreign station identifiers, frame-based completion, expiration and retained-observation reconciliation. Positive replay compares logical queue/history/receipt/reporting state while allowing legitimate retention-clock advancement. Denied cases additionally compare cutoff state. These tests are at the application command boundary; HTTP authentication/middleware and physical audio are not requalified by synthetic reports.

Existing native azuractl dependency probes check ready, nonexistent role, incomplete schema, stopped server and recovery. No password-authentication claim is made for private local-trust sockets. A restarted server must retain logical queue/history/receipt state; this uses a new application process and does not promise automatic in-process retry.

The batch then copies the actual stopped database checkpoint from the earlier failed upgrade run, points the COPY at a new private socket and invokes the real application --bootstrap setup. It requires the retained user and baseline-only migration ledger, complete upgrade and identical retained user data/current schema. Complete original-cluster file hash ledgers before/after demonstrate that the failed checkpoint was not changed. All old evidence remains preserved.

## Controls and limits

The administrator wrapper verifies original source/runner hashes, exact installed inventory, package checks and empty owned standard backup directory. A new private cluster/run is used; commands have SQL/lock/process bounds. Existing native ownership is unchanged. The fixed migration backup directory remains an explicit separate M11 path/recovery integration concern. The prior successful fresh and upgrade phase assertions are not repeated.

Native shell/PHP syntax, denial guards and a no-database current-protocol frame/identity smoke check pass. The new installed workflow harness has not run. Evidence must distinguish harness/environment defects from demonstrated application defects; no accepted assertion is weakened. Synthetic metadata fixtures are not valid audio files and make no decoding/playback claim. No graph/runtime/encoder/storage architecture work is included.
'''.replace('fresh20','fresh 20').replace('upgrade22','upgrade 22').replace('same75','same 75'))
print(json.dumps(result,indent=2))
