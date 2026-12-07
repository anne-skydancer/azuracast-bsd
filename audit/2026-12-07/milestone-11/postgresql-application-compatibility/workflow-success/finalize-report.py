from pathlib import Path
import json,hashlib,subprocess,shutil,re,collections
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';old=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';a=r/'audit/2026-12-07/milestone-11/postgresql-application-compatibility';out=a/'workflow-success';d=json.loads((out/'review.json').read_text())
jobs={p.name.removeprefix('job-'):json.loads(p.read_text()) for p in (out/'fixture').glob('job-*.json')}
accepted_feedback=[];accepted_next=[];denied=[]
for name,j in jobs.items():
 w=json.loads((out/'fixture'/('worker-'+name)).read_text())
 if 'denied' in j:
  assert w.get('denied') is True and j['denied'] in w['reason'];denied.append(w['reason'])
 elif j['action']=='feedback':
  assert w.get('accepted') is True and w['result'] is True;accepted_feedback.append(j['event'])
 else:
  assert w.get('accepted') is True and isinstance(w['result'].get('uri'),str) and w['result']['uri'];accepted_next.append(w['result']['uri'])
assert len(accepted_feedback)==6 and len(set(accepted_feedback))==3 and len(accepted_next)==8 and len(denied)==3
snapshot=json.loads((out/'fixture/before-restart.json').read_text());history={int(x['id']):x for x in snapshot['history']}
assert len(history)==2 and len(snapshot['receipts'])==3
for receipt in snapshot['receipts']:
 assert int(receipt['history_id']) in history and int(history[int(receipt['history_id'])]['station_id'])==int(receipt['station_id'])
reconciled=[int(x['id']) for x in snapshot['history'] if json.loads(x['engine_playback']).get('reconciled')];assert len(reconciled)==1
v1=(r/'build/qualification/m11-pg-application/workflows.php').read_text();v2=(r/'build/qualification/m11-pg-application/workflows-v2.php').read_text()
labels=lambda text:collections.Counter(re.findall(r"check\('([^']+)'",text));assert not (labels(v1)-labels(v2))
d.update({'accepted_feedback_deliveries':6,'distinct_accepted_feedback_event_ids':3,'accepted_nextsong_deliveries':8,'negative_feedback_results':denied,'receipt_history_station_links_verified':True,'reconciled_history_ids':reconciled,'original_workflow_assertion_labels_preserved':True})
(out/'review.json').write_text(json.dumps(d,indent=2)+'\n')
shutil.copyfile(c/'review-pg-workflow-success.py',out/'review-evidence.py')
report='''# PostgreSQL application compatibility qualification — 7 December 2026

**Result: compatible within the tested installed profile; ready for review.** No PostgreSQL/application repair was required. Runtime2 remains a qualification candidate and has not replaced the accepted baseline. M11 installation and production readiness are not declared complete.

## Profile and reproducibility

Target: disposable azuracast-test, FreeBSD15.1-RELEASE-p8/amd64. Administrator-installed PostgreSQL18.7, server LLVM=off and pg_jit_available()=false, with PHP8.5.13_1/pdo_pgsql. Doctrine DBAL4.4.3, ORM3.6.7 and Migrations3.9.7 use the unchanged production lock/vendor construction. Exact62-package closure options/hashes and75 installed identities are retained in the 6 December prepared-inputs and installed evidence. Package files/dependencies were checked before workflow execution; inventory did not change during qualification.

Application source:2e531489a26d04d0ecad334f8b2b9f1d07d918e7, unchanged through qualified revisionc7bec16e28f66343c6db4795e8a70e1d64e60f6a. Workflow PHP/runner/administrator SHA-256 values are in workflow-success/review.json. Frozen source archive SHA-25677c8ea995a58c909453a71ec7abf066dc48b46b9e21b6237260f738c68fe9432; freshly constructed production vendor SHA-2566bab2d1eccd358cb702bc2a2793cf9f19c8f009d08b5b02e7a8b4d338d9acf92. No private qualification vendor tree was shipped.

The database binaries/libraries/ICU data use normal installed /usr/local paths. Application code/vendor are a frozen test payload, not an accepted main-package installation. Application PHP runs as the password-disabled m11pgqual fixture identity and connects with a non-superuser SQL application role to owned0700 socket-only clusters. Environment inheritance is cleared; no private ICU adapter, LD_PRELOAD or relocated library path is used. Cache uses the existing disabled-Redis/filesystem fixture profile.

Executed procedures are preserved in build/qualification/m11-pg-application: compatibility.php with run-installed.sh (fresh/upgrade), run-upgrade-installed.sh (upgrade-only), workflows-v2.php with run-workflows-v2.sh (workflow/verify/recover), and the guarded administrator wrappers. The workflow runner uses real azuractl probe -s postgresql, native pg_ctl and the existing application setup/migration/backup commands. Wrappers have state guards and are execution records, not instructions to rerun blindly over existing evidence.

## Completed results

| Area | Verified result |
|---|---|
| Fresh schema and upgrade |20 fresh and22 upgrade assertion labels pass. All8 migrations and36 mappings validate with no schema drift. Fresh/upgrade table, constraint, index, extension and migration-version catalogs match. Captured catalogs contain38 public tables,363 constraints,125 indexes and the default plpgsql extension; these counts do not claim independent attack tests for every constraint. The baseline rejects an unrelated nonempty schema. |
| ORM and setup | User persistence, bound scalar/JSONB/microsecond handling, conflict-ignore, rollback and subsequent connection use pass. Repeated real setup preserves users, onboarding and default-storage metadata. Application pg_dump/transactional psql restore succeeds; deliberately invalid restore is atomic. |
| Queue concurrency | Actual scheduler creates12 rows across two independent station libraries. Barrier-controlled groups use8 separate next-song PHP workers. Distinct claims remain distinct; simultaneous identical claims consume one row; replay reuses its row; claim requires a transaction; rollback leaves the row available for valid retry. |
| Feedback and reconciliation |9 feedback PHP workers produce6 successful acknowledgements for3 distinct accepted event IDs, with3 persisted receipts and2 histories. Concurrent/restarted-process replay does not duplicate records. Payload conflict, foreign-station IDs and expired direct delivery are denied without logical/cutoff mutations. Retained expired observations reconcile into a distinct history; replay remains idempotent and receipt/history station links agree. These are synthetic reported observations, not physical playback. |
| Readiness and restart | Existing azuractl probe passes for the valid database and fails for nonexistent role, incomplete schema and the administratively stopped owned server. Restart restores readiness and identical logical queue/history/receipt/reporting state. This is clean stop/start and a new application connection, not crash/power-loss testing or an automatic in-process retry promise. |
| Incomplete setup recovery | A COPY of the actual earlier failed upgrade checkpoint retains its user and baseline-only ledger, completes real setup through all8 migrations and has no current-schema drift. Original user identifiers/data are unchanged. All2,039 original checkpoint file hashes remain identical. |
| Cleanup | Workflow23, restart1 and recovery6 assertion labels pass. Both owned database instances stop cleanly; final pg_ctl status is3 and neither PID file remains. The standard pre-migration backup is removed after successful migration. |

## Failures and interpretation

Earlier failed attempts remain preserved. Three fixture prerequisites were corrected: omitted empty plugins/.gitkeep, absent standard /var/azuracast/backups, and an unrefreshed inverse playlist collection. The lookup repair follows the accepted broadcast harness's refresh/refetch practice. Application code and original assertions were preserved; no PostgreSQL incompatibility was demonstrated. Final workflow server diagnostics contain only the intended wrong-role FATAL and missing-station-table ERROR; recovery has no ERROR/FATAL/PANIC. Earlier unique/invalid-restore diagnostics are expected negative controls.

Both PostgreSQL candidates are18.7; the LLVM-disabled candidate lacks optional SQL JIT. The earlier exact-package comparison also records compiler-origin differences and PostgreSQL dependency closure17 versus9. This installed qualification matches accepted application assertions/current mappings; it does not repeat installation of the LLVM-enabled baseline or establish production performance. Prior security/backport/advisory assessments remain independent; none is suppressed or inferred clean by these results.

## Remaining installation and release gates

Complete native bootstrap bindings remain separate: recoverable local PostgreSQL/Valkey provisioning, existing installation/backup recognition, trusted identities/directories, packaged service configuration/readiness, ports/TLS, actual boot and recovery. Reuse existing setup commands, lifecycle ownership, probes and templates. PostgreSQL/Valkey remain OS-owned dependencies and application services retain the accepted native owner.

The production payload must include required empty directories. Migration recovery still uses /var/azuracast/backups despite the fixture's external data root; configurable installed-path/recovery integration is not qualified here. Unknown clusters or existing dumps must receive explicit state-aware handling. No production service-identity separation or SCRAM-password qualification follows from the shared-UID/local-trust fixture. HTTP middleware, actual decoded broadcasting, mandatory SFTP functional workflows, full installation/upgrade/rollback and representative performance/endurance remain their existing separate gates. Accepted M1–M10 baselines are preserved.

**Recommendation:** review this compatibility evidence, then continue the M11 installed CLI/bootstrap integration gate, beginning with complete payload layout, trusted directory/identity preparation and recoverable database state handling. Keep candidate adoption, security disposition and representative application performance decisions explicit. Do not treat this report as authorization for production deployment or architectural expansion.

## Evidence

Fresh result: /repos/m11-pg-app-resume.mSgdPkgj.tar.gz (SHA-256726799f9efb748e29a777b8893983df4da0faa90a1791b7cd23b9b1e03f795ab).

Upgrade result: /repos/m11-pg-app-resume.5sHHyHBj.tar.gz (SHA-256dadd5ce247c978de1ac5956ee5b94035f4e971cda3825b0c735e93bffc7bb0c4).

Workflow/recovery result: /repos/m11-pg-app-resume.z998ymht.tar.gz (SHA-2567a5a5e1a0a9f79c3e98195255eedcff9a3632acddecc469cdb0c1b0ab611afcc;56,152,782 bytes). workflow-success contains bounded text/JSON diagnostics, jobs/results, frame/state evidence and original-checkpoint hash ledgers. Original root archives/databases and permissions remain preserved. No production database, new privilege or Git push was used by engineering.
'''
fixes=[('FreeBSD15','FreeBSD 15'),('PostgreSQL18','PostgreSQL 18'),('PHP8','PHP 8'),('DBAL4','DBAL 4'),('ORM3','ORM 3'),('Migrations3','Migrations 3'),('Exact62','Exact 62'),('and75','and 75'),('source:2e','source: 2e'),('revisionc7','revision c7'),('SHA-25677','SHA-256 77'),('SHA-2566bab','SHA-256 6bab'),('owned0700','owned 0700'),('|20 fresh and22','| 20 fresh and 22'),('All8','All 8'),('and36','and 36'),('contain38','contain 38'),('tables,363','tables, 363'),('constraints,125','constraints, 125'),('creates12','creates 12'),('use8','use 8'),('|9 feedback','| 9 feedback'),('produce6','produce 6'),('for3','for 3'),('with3','with 3'),('and2 histories','and 2 histories'),('all8','all 8'),('All2,039','All 2,039'),('Workflow23','Workflow 23'),('restart1','restart 1'),('recovery6','recovery 6'),('is3','is 3'),('are18.7','are 18.7'),('closure17 versus9','closure 17 versus 9'),('SHA-256726','SHA-256 726'),('SHA-256dadd','SHA-256 dadd'),('SHA-2567a5','SHA-256 7a5'),('afcc;56','afcc; 56')]
for x,y in fixes:report=report.replace(x,y)
(a/'REPORT.md').write_text(report)
status='''# M11 PostgreSQL application compatibility — complete within tested scope; review pending

Fresh20/upgrade22 assertion labels pass. The workflow23, restart1 and actual-checkpoint recovery6 groups also pass. The normal installed LLVM-disabled PostgreSQL18.7 profile is compatible with the tested application schema/ORM/setup/queue/feedback/reconciliation and recovery controls.17 PHP workers exercise callbacks;3 negative feedback cases make no unauthorized mutation. Both owned databases stop cleanly;2,039 original checkpoint file hashes are unchanged. Exact catalogs, source/package pins, commands, diagnostics and limits are in audit/2026-12-07/milestone-11/postgresql-application-compatibility/REPORT.md and workflow-success/review.json.

Runtime2 remains a qualification candidate pending review. Complete native bootstrap/service/identity/path integration, mandatory SFTP, HTTP/audio deployment qualification and representative performance/endurance remain separate gates. Existing advisory/security dispositions are independent. The fixed migration backup path and required empty plugin directory remain explicit installed-payload/configuration requirements. No baseline promotion, production modification, extra privilege, push or next-milestone implementation occurred.
'''
for x,y in [('Fresh20','Fresh 20'),('upgrade22','upgrade 22'),('workflow23','workflow 23'),('restart1','restart 1'),('recovery6','recovery 6'),('PostgreSQL18','PostgreSQL 18'),('controls.17','controls. 17'),('callbacks;3','callbacks; 3'),('cleanly;2','cleanly; 2')]:status=status.replace(x,y)
(a/'STATUS.md').write_text(status);(old/'STATUS.md').write_text(status)
print(json.dumps({'accepted_feedback_deliveries':6,'distinct_accepted_events':3,'receipt_links_verified':True,'reconciled_history_ids':reconciled,'report':str(a/'REPORT.md')},indent=2))
