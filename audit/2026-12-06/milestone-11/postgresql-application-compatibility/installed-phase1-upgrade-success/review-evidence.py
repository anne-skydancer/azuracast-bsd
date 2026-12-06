from pathlib import Path,PurePosixPath
import json,tarfile,hashlib,subprocess,shutil
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';a=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';out=a/'installed-phase1-upgrade-success';out.mkdir(exist_ok=False)
archive=Path('/repos/m11-pg-app-resume.5sHHyHBj.tar.gz');expected='dadd5ce247c978de1ac5956ee5b94035f4e971cda3825b0c735e93bffc7bb0c4';assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected
prefix='m11-pg-app-resume.5sHHyHBj';run='m11-pg-app-batch.cgyGIP6C/home/run.M4wc0WwY';texts={};names=set()
with tarfile.open(archive) as t:
 for m in t:
  p=PurePosixPath(m.name);assert not p.is_absolute() and '..' not in p.parts and p.parts[0] in [prefix,'m11-pg-app-batch.cgyGIP6C','backups'];assert m.isfile() or m.isdir();assert m.name not in names;names.add(m.name)
  relative=m.name[len(prefix)+1:] if m.name.startswith(prefix+'/') else ('fixture/'+m.name[len(run)+1:] if m.name.startswith(run+'/') else None)
  if relative is None or not m.isfile():continue
  if relative.startswith(('fixture/cluster/','fixture/data/','fixture/socket/')):continue
  if '/temp/' in relative and not relative.endswith(('php_errors.log','app-2026-12-06.log')):continue
  if relative.endswith(('database.sql','invalid-restore.sql')):continue
  assert m.size<10*1024*1024
  text=t.extractfile(m).read().decode();texts[relative]=text;p=out/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
checks=json.loads(texts['fixture/upgrade/checks.json']);catalog=json.loads(texts['fixture/upgrade/catalog.json']);fresh=json.loads((a/'installed-phase1-attempt2/fixture/fresh/catalog.json').read_text())
assert all(checks.values()) and len(checks)==22
assert 'upgrade_application_phase_exit_status=0' in texts['result.txt']
assert 'test_exit_status=0' in texts['fixture/result.txt'] and 'shutdown_exit_status=0' in texts['fixture/result.txt'] and 'post_shutdown_status=3' in texts['fixture/result.txt']
assert run+'/cluster/postmaster.pid' not in names
assert json.loads(texts['fixture/upgrade/schema-diff.json'])==[]
same={k:catalog[k]==fresh[k] for k in ['mappings','tables','constraints','indexes','extensions']};assert all(same.values()),same
assert [x['version'] for x in catalog['migrations']]==[x['version'] for x in fresh['migrations']]
assert texts['installed-before.txt']==texts['installed-after.txt']
assert 'backups/pre_migration_db.sql' not in names
review={'archive_sha256':expected,'archive_bytes':archive.stat().st_size,'upgrade_distinct_assertion_labels':len(checks),'upgrade_all_passed':True,'fresh_all_20_labels_previously_passed':True,'fresh_upgrade_catalog_semantics_equal':same,'migration_version_lists_equal':True,'mapping_count':catalog['mappings'],'migration_count':len(catalog['migrations']),'upgraded_user_retained':True,'repeat_setup_user_onboarding_storage_retained':True,'bound_type_and_atomic_restore_controls_passed':True,'installed_inventory_unchanged':True,'clean_shutdown':True,'postmaster_pid_absent':True,'pre_migration_backup_removed_on_success':True,'complete_postgresql_application_qualification':False,'remaining':['concurrent queue claims and application mutations','feedback retries/deduplication/reconciliation','connection outage/recovery','recovery of an actually incomplete application setup checkpoint','native bootstrap and installed path/identity/service integration separate M11 gate','representative application performance separate gate']}
(out/'review.json').write_text(json.dumps(review,indent=2)+'\n')
(out/'REVIEW.md').write_text('''# Installed PostgreSQL compatibility — fresh and upgrade phase results

Upgrade evidence SHA-256:dadd5ce247c978de1ac5956ee5b94035f4e971cda3825b0c735e93bffc7bb0c4. The root phase and PHP test return0; owned PostgreSQL shutdown returns0, subsequent pg_ctl status is3, and no postmaster.pid remains. The75-package inventory is unchanged. The migration recovery dump is absent after successful upgrade.

All22 distinct upgrade assertion labels pass. The earlier fresh branch's20 labels remain valid and were not repeated. The upgrade creates the accepted first baseline, persists its user, applies all8 migrations and retains the user. Both fresh and upgrade produce36 valid mappings and empty schema diffs. Their ordered table, constraint, index and extension catalogs are identical, and migration-version lists match. Migration execution timestamps are intentionally not compared.

Both branches verify the actual installed no-JIT server and non-superuser DBAL role, ORM persistence, bound types/JSONB/microseconds, conflict-ignore, rollback and subsequent connection use, repeated real application setup preserving user/onboarding/default storage metadata, application dump/restore and atomic invalid restore. These are native /usr/local package paths without the private ICU adapter. Expected unique/invalid-restore SQL errors are controlled negative cases, not a clean-error-log claim.

The plugins fixture omission and standard pre-migration backup-directory prerequisite are documented in the preceding attempts. This success used the unchanged PHP assertions; only the required directory preparation and upgrade-only selection changed. The fixed migration backup path's relationship to external data-root selection remains a separate M11 installed configuration/recovery concern.

This establishes the initial schema/ORM/setup compatibility phase only. Concurrent queue/feedback/reconciliation, outage/recovery and recovery from an actual failed setup checkpoint remain to be tested. Complete native bootstrap bindings, installed services/boot, production performance and advisory assessments remain separate gates. Runtime2 has not replaced the accepted package baseline.
'''.replace('SHA-256:dadd','SHA-256: dadd').replace('return0','return 0').replace('returns0','returns 0').replace('is3','is 3').replace('The75','The 75').replace('All22','All 22').replace("branch's20","branch's 20").replace('all8','all 8').replace('produce36','produce 36'))
(a/'STATUS.md').write_text('''# M11 PostgreSQL application compatibility — initial installed phase passed

The fresh20 and upgrade22 distinct assertion labels pass using the normal installed LLVM-disabled PostgreSQL18.7/PHP profile, with no ICU relocation adapter. All8 migration versions,36 valid ORM mappings and empty schema diffs are recorded. Fresh/upgrade catalog definitions match. Both controlled runs stopped their owned database cleanly and preserved the75-package inventory.

See installed-phase1-upgrade-success/REVIEW.md and preceding immutable attempt evidence. The test-source plugins omission and missing standard backup directory were repaired as documented fixture prerequisites without changing application code or weakening assertions. Migration recovery still uses a fixed standard backup path; its installed data-root integration remains a separate M11 gate.

The overall compatibility assignment remains active: queue concurrency, feedback/reconciliation, database outage/recovery and an actual incomplete setup checkpoint require focused tests. Native bootstrap bindings and installed service/boot/identity/path integration remain separate. Runtime2 remains a candidate; performance and advisory assessments are independent. No production infrastructure changes, additional privileges or pushes were performed by engineering.
'''.replace('fresh20','fresh 20').replace('upgrade22','upgrade 22').replace('PostgreSQL18','PostgreSQL 18').replace('All8','All 8').replace('versions,36','versions, 36').replace('the75','the 75'))
print(json.dumps(review,indent=2))
