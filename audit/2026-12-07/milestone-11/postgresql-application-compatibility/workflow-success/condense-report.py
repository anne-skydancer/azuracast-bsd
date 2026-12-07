from pathlib import Path
import json,shutil
r=Path('/repos/azuracast-bsd');a=r/'audit/2026-12-07/milestone-11/postgresql-application-compatibility';old=r/'audit/2026-12-06/milestone-11/postgresql-application-compatibility';d=json.loads((a/'workflow-success/review.json').read_text());fresh=json.loads((old/'installed-phase1-attempt2/fixture/fresh/catalog.json').read_text())
assert d['package_versions']['php85']=='8.5.13_1' and d['package_versions']['postgresql18-server']=='18.7'
assert fresh['extensions']==[{'extname':'plpgsql','extversion':'1.0'}],fresh['extensions']
shutil.copyfile(a/'REPORT.md',a/'METHOD-AND-LIMITS.md')
(a/'REPORT.md').write_text('''# PostgreSQL application compatibility — 7 December 2026

**Passed within the tested installed profile; ready for review.** No PostgreSQL or application-source repair was required. Runtime2 remains a qualification candidate; this is not production performance acceptance or complete M11 installation qualification.

## Tested profile

Disposable azuracast-test, FreeBSD15.1-RELEASE-p8/amd64; PostgreSQL18.7 with server LLVM=off and pg_jit_available()=false; PHP8.5.13_1/pdo_pgsql; Doctrine DBAL4.4.3, ORM3.6.7 and Migrations3.9.7. Normal /usr/local database binaries/libraries/ICU data were used without the private relocation adapter. Application code and fresh production vendor were supplied as frozen test inputs, not an accepted main-package installation.

Application source2e531489a26d04d0ecad334f8b2b9f1d07d918e7 is unchanged through qualified revisionc7bec16e28f66343c6db4795e8a70e1d64e60f6a. Exact package options/hashes, source/runner hashes, commands and evidence receipts are retained in METHOD-AND-LIMITS.md and workflow-success/review.json. The75-package installed inventory remained unchanged during testing.

## Completed checks

| Area | Actual result |
|---|---|
| Schema/ORM | Fresh20 and upgrade22 assertion labels pass. All8 migrations and36 mappings validate with empty schema diffs. Fresh/upgrade catalogs match:38 public tables,363 constraints,125 indexes and plpgsql1.0. Persistence, bound types/JSONB/microseconds, conflict handling and rollback pass. |
| Application setup | Repeated real setup preserves users/onboarding/default storage metadata. Real application dump/restore succeeds; invalid restore is atomic. Subsequent setup also retains queue/history/receipts. |
| Queue concurrency | Scheduler creates12 synthetic queue rows across independent station libraries. Eight next-song PHP workers in barrier-controlled groups verify distinct/identical claims, replay, transaction requirement, rollback and valid retry. |
| Feedback | Nine feedback workers produce six successful acknowledgements for three distinct accepted event IDs, three receipts and two histories. Concurrent/restarted-process replay is idempotent. Payload conflict, foreign station IDs and expired direct delivery are rejected without unauthorized mutation. Retained observations reconcile and replay without duplicates; station/history receipt links agree. |
| Readiness/restart | Existing native probe accepts the valid database and rejects nonexistent role, incomplete schema and the stopped server. Administrative stop/start restores readiness and identical persisted logical state. |
| Incomplete setup recovery | A copy of the actual failed checkpoint retains its user, advances from the initial baseline through all eight migrations and has no schema drift. All2,039 original checkpoint file hashes remain unchanged. |
| Cleanup | Workflow23, restart1 and recovery6 assertion labels pass. Both owned databases stop cleanly; final pg_ctl status is3 and neither PID file remains. |

## Failures and remaining limits

Earlier failed runs remain preserved. Fixture corrections addressed the omitted empty plugins directory, missing standard pre-migration backup directory and stale inverse playlist collection. Existing application/accepted assertions were retained. No PostgreSQL incompatibility was demonstrated. Final workflow diagnostics contain only the intended wrong-role FATAL and missing-table ERROR; recovery has no ERROR/FATAL/PANIC. Other deliberate SQL negative controls are documented separately.

Both database candidates are18.7; the LLVM-disabled candidate lacks optional SQL JIT. The earlier exact-package comparison also records compiler-origin differences. Installed LLVM-enabled baseline testing and production performance were not repeated or inferred here. Existing dependency advisory dispositions remain separate.

Scope limits: synthetic command-level reports, filesystem cache/private local-trust sockets and a non-superuser SQL role. These do not qualify physical audio, HTTP middleware, Valkey integration, SCRAM passwords, production OS-identity separation, crash/power-loss recovery, automatic in-process retries or representative workload/endurance performance.

## Separate M11 installation gate and recommendation

Proceed next, after review, to installed CLI/bootstrap integration: complete payload layout, trusted identities/directories, recoverable local PostgreSQL/Valkey provisioning and explicit recognition/preservation of existing clusters/data/backups. Reuse existing application setup commands, lifecycle facilities, dependency probes and templates. Preserve OS ownership of PostgreSQL/Valkey and the accepted application-service owner.

The fixed /var/azuracast/backups migration-recovery path still needs its installed data-root integration reviewed. Required empty directories must be packaged. Native services/boot, TLS/ports, mandatory SFTP functional workflows, full installation/upgrade/rollback and release qualification remain outstanding. Runtime2 adoption is a separate review decision. No production modification, extra privilege or Git push was performed by engineering.
'''.replace('FreeBSD15','FreeBSD 15').replace('PostgreSQL18','PostgreSQL 18').replace('PHP8','PHP 8').replace('DBAL4','DBAL 4').replace('ORM3','ORM 3').replace('Migrations3','Migrations 3').replace('source2e','source 2e').replace('revisionc7','revision c7').replace('The75','The 75').replace('Fresh20','Fresh 20').replace('upgrade22','upgrade 22').replace('All8','All 8').replace('and36','and 36').replace('match:38','match: 38').replace('tables,363','tables, 363').replace('constraints,125','constraints, 125').replace('plpgsql1.0','plpgsql 1.0').replace('creates12','creates 12').replace('All2,039','All 2,039').replace('Workflow23','Workflow 23').replace('restart1','restart 1').replace('recovery6','recovery 6').replace('is3','is 3').replace('are18.7','are 18.7'))
print('Concise report and full method/limits supplement prepared; installed extension plpgsql1.0 verified.')
