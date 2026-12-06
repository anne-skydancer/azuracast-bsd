from pathlib import Path
import json,hashlib,subprocess,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';b=r/'build/qualification/m11-pg-application';review=a/'installed-phase1-attempt1'
receipt=json.loads((a/'installed-batch-v1.json').read_text());ledger=receipt['member_ledger'];script=(c/'resume-layout.sh.in').read_text()
for key,path in [('RUN_SHA','run-installed.sh'),('PHP_SHA','compatibility.php'),('FACTORY_SHA','application/backend/src/AppFactory.php'),('PLUGINS_SHA','application/backend/src/Plugins.php')]:script=script.replace('@'+key+'@',ledger[path]['sha256'])
inventory=(review/'installed-after.txt').read_bytes();script=script.replace('@INVENTORY_SHA@',hashlib.sha256(inventory).hexdigest());assert not __import__('re').search(r'@[A-Z_]+@',script)
target=b/'resume-layout.sh';target.write_text(script)
checks={}
for label,args,expected in [('syntax',['/bin/sh','-n',str(target)],0),('help',['/bin/sh',str(target),'--help'],0),('unprivileged_denied',['/bin/sh',str(target),'run'],1)]:
 p=subprocess.run(args,capture_output=True,text=True);assert p.returncode==expected,(p.stdout,p.stderr)
 if label=='unprivileged_denied':assert 'Administrator execution is required.' in p.stderr
 checks[label]={'exit_status':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
shutil.copyfile(c/'pg-startup-precheck.php',b/'startup-precheck.php')
result={'resume_script':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'checks':checks,'installed_inventory_sha256':hashlib.sha256(inventory).hexdigest(),'operation':'Restore missing empty source plugins/.gitkeep in the dedicated qualification input only; rerun unchanged PHP assertions against a fresh private cluster using existing installed packages and fixture identity.','no_package_installation':True,'previous_evidence_preserved':True,'target_resume_executed':False}
(review/'resume-preparation.json').write_text(json.dumps(result,indent=2)+'\n')
(review/'REVIEW.md').write_text('''# Installed PostgreSQL phase1 — first attempt review

Archive SHA-256: `a995887ff83c37c19c142ee64713e9a92cce07d40833b6a757fb8bd622e76e98` (6,987,698 bytes). Read and selected text members copied without extracting or executing archived database payloads. Complete root evidence and private database files remain preserved in the original archive/live fixture.

## Successful installation and fixture controls

Installed inventory exactly equals the expected75-package union of the26 original packages and62 candidate closure members. The batch reached its application phase only after package dependency/file checks and the exact installed inventory/identity checks succeeded. PHP8.5.13_1 and PostgreSQL18.7 run from normal /usr/local paths. The disposable cluster initialized, started, and created its non-superuser application role/fresh database. No ICU relocation helper was used. Shutdown returned0, subsequent pg_ctl status returned3 and postmaster.pid is absent from archived cluster state.

## Application test failure

The root phase and PHP fixture return255. No application database assertion ran. AppFactory::createContainerBuilder invokes Plugins on the code root's plugins directory; the qualification source export omitted that directory. The frozen repository contains the empty `plugins/.gitkeep` file, but the selected source export omitted the entire plugins prefix. This is a demonstrated distribution-input/fixture-layout omission, not evidence of a PostgreSQL/JIT, ORM or migration defect. The same source export must not be reused as a complete application layout without restoring this requirement; the main distribution payload still needs its separate installation gate.

Reproduced against a copy of the exact staged source/fresh vendor using the existing private native PHP tool: missing directory fails with the same DirectoryNotFoundException. Restoring only the exact empty tracked placeholder permits application/container construction, all36 mapping metadata loads and setup/migration command registration, with the DBAL connection still unconnected. Both outputs are recorded in review.json. The original bundle, original staging and target failure evidence were not modified by the local reproduction. This local precheck is not installed database qualification.

## Narrow reviewed resume

resume-layout.sh verifies original assertion/runner/application source hashes, the exact75-package inventory and package checks. It adds only the required root-owned empty plugins placeholder in the dedicated target fixture, then reuses the unchanged test assertions, installed packages and m11pgqual account with a new private run directory/cluster. It neither reinstalls packages nor reinitializes the failed cluster. Original runs are preserved, and evidence includes both old/new private runs. No production/bootstrap service binding is implemented or altered.

Target application compatibility remains incomplete. Concurrent queue/feedback/reconciliation, outage/retry, controlled application setup interruption and full native bootstrap remain separate outstanding checks/gates.
'''.replace('expected75','expected 75').replace('the26','the 26').replace('and62','and 62').replace('PHP8','PHP 8').replace('PostgreSQL18','PostgreSQL 18').replace('returned0','returned 0').replace('returned3','returned 3').replace('return255','return 255').replace('all36','all 36').replace('exact75','exact 75'))
(a/'STATUS.md').write_text('''# M11 PostgreSQL application compatibility — initial installed attempt

Installation succeeded: the expected75 installed package identities are present. The private server initialized and stopped cleanly using standard installed binaries/libraries and no ICU relocation adapter. The application test phase failed before database assertions because the qualification source export omitted the required empty plugins directory. See installed-phase1-attempt1/REVIEW.md and review.json for exact evidence and a local reproduction/repair precheck.

A guarded layout-only resume is prepared: restore the exact tracked empty plugins/.gitkeep in the dedicated test input, verify existing package/source identities, and rerun unchanged assertions using a new private cluster. No package reinstall, production changes, previous-cluster reinitialization or assertion weakening is involved. Target application compatibility is not yet established.

Queue concurrency, feedback/reconciliation, outage/retry, application setup interruption and complete native bootstrap remain outstanding. Concrete native bootstrap bindings remain a separate M11 installation gate; PostgreSQL/Valkey and application-service ownership remain unchanged. Runtime2 remains a candidate; performance and advisory assessments stay separate.
'''.replace('expected75','expected 75'))
print(json.dumps(result,indent=2))
