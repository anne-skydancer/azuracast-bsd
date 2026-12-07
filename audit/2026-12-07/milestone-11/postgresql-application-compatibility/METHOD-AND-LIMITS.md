# PostgreSQL application compatibility qualification — 7 December 2026

**Result: compatible within the tested installed profile; ready for review.** No PostgreSQL/application repair was required. Runtime2 remains a qualification candidate and has not replaced the accepted baseline. M11 installation and production readiness are not declared complete.

## Profile and reproducibility

Target: disposable azuracast-test, FreeBSD 15.1-RELEASE-p8/amd64. Administrator-installed PostgreSQL 18.7, server LLVM=off and pg_jit_available()=false, with PHP 8.5.13_1/pdo_pgsql. Doctrine DBAL 4.4.3, ORM 3.6.7 and Migrations 3.9.7 use the unchanged production lock/vendor construction. Exact 62-package closure options/hashes and 75 installed identities are retained in the 6 December prepared-inputs and installed evidence. Package files/dependencies were checked before workflow execution; inventory did not change during qualification.

Application source: 2e531489a26d04d0ecad334f8b2b9f1d07d918e7, unchanged through qualified revision c7bec16e28f66343c6db4795e8a70e1d64e60f6a. Workflow PHP/runner/administrator SHA-256 values are in workflow-success/review.json. Frozen source archive SHA-256 77c8ea995a58c909453a71ec7abf066dc48b46b9e21b6237260f738c68fe9432; freshly constructed production vendor SHA-256 6bab2d1eccd358cb702bc2a2793cf9f19c8f009d08b5b02e7a8b4d338d9acf92. No private qualification vendor tree was shipped.

The database binaries/libraries/ICU data use normal installed /usr/local paths. Application code/vendor are a frozen test payload, not an accepted main-package installation. Application PHP runs as the password-disabled m11pgqual fixture identity and connects with a non-superuser SQL application role to owned 0700 socket-only clusters. Environment inheritance is cleared; no private ICU adapter, LD_PRELOAD or relocated library path is used. Cache uses the existing disabled-Redis/filesystem fixture profile.

Executed procedures are preserved in build/qualification/m11-pg-application: compatibility.php with run-installed.sh (fresh/upgrade), run-upgrade-installed.sh (upgrade-only), workflows-v2.php with run-workflows-v2.sh (workflow/verify/recover), and the guarded administrator wrappers. The workflow runner uses real azuractl probe -s postgresql, native pg_ctl and the existing application setup/migration/backup commands. Binary payload SHA-256 values and native manifest checksums are in workflow-success/binary-payload-hashes.json. They are derived from checksum-pinned packages and linked to successful installed pkg file checks, not a separately captured target sha256 invocation. Wrappers have state guards and are execution records, not instructions to rerun blindly over existing evidence.

## Completed results

| Area | Verified result |
|---|---|
| Fresh schema and upgrade | 20 fresh and 22 upgrade assertion labels pass. All 8 migrations and 36 mappings validate with no schema drift. Fresh/upgrade table, constraint, index, extension and migration-version catalogs match. Captured catalogs contain 38 public tables, 363 constraints, 125 indexes and the default plpgsql extension; these counts do not claim independent attack tests for every constraint. The baseline rejects an unrelated nonempty schema. |
| ORM and setup | User persistence, bound scalar/JSONB/microsecond handling, conflict-ignore, rollback and subsequent connection use pass. Repeated real setup preserves users, onboarding and default-storage metadata. Application pg_dump/transactional psql restore succeeds; deliberately invalid restore is atomic. |
| Queue concurrency | Actual scheduler creates 12 rows across two independent station libraries. Barrier-controlled groups use 8 separate next-song PHP workers. Distinct claims remain distinct; simultaneous identical claims consume one row; replay reuses its row; claim requires a transaction; rollback leaves the row available for valid retry. |
| Feedback and reconciliation | 9 feedback PHP workers produce 6 successful acknowledgements for 3 distinct accepted event IDs, with 3 persisted receipts and 2 histories. Concurrent/restarted-process replay does not duplicate records. Payload conflict, foreign-station IDs and expired direct delivery are denied without logical/cutoff mutations. Retained expired observations reconcile into a distinct history; replay remains idempotent and receipt/history station links agree. These are synthetic reported observations, not physical playback. |
| Readiness and restart | Existing azuractl probe passes for the valid database and fails for nonexistent role, empty schema (station table absent) and the administratively stopped owned server. Restart restores readiness and identical logical queue/history/receipt/reporting state. This is clean stop/start and a new application connection, not crash/power-loss testing or an automatic in-process retry promise. |
| Incomplete setup recovery | A COPY of the actual earlier failed upgrade checkpoint retains its user and baseline-only ledger, completes real setup through all 8 migrations and has no current-schema drift. Original user identifiers/data are unchanged. All 2,039 original checkpoint file hashes remain identical. |
| Cleanup | Workflow 23, restart 1 and recovery 6 assertion labels pass. Both owned database instances stop cleanly; final pg_ctl status is 3 and neither PID file remains. The standard pre-migration backup is removed after successful migration. |

## Failures and interpretation

Earlier failed attempts remain preserved. Three fixture prerequisites were corrected: omitted empty plugins/.gitkeep, absent standard /var/azuracast/backups, and an unrefreshed inverse playlist collection. The lookup repair follows the accepted broadcast harness's refresh/refetch practice. Application code and original assertions were preserved; no PostgreSQL incompatibility was demonstrated. Final workflow server diagnostics contain only the intended wrong-role FATAL and missing-station-table ERROR; recovery has no ERROR/FATAL/PANIC. Earlier unique/invalid-restore diagnostics are expected negative controls.

Both PostgreSQL candidates are 18.7; the LLVM-disabled candidate lacks optional SQL JIT. The earlier exact-package comparison also records compiler-origin differences and PostgreSQL dependency closure 17 versus 9. This installed qualification matches accepted application assertions/current mappings; it does not repeat installation of the LLVM-enabled baseline or establish production performance. Prior security/backport/advisory assessments remain independent; none is suppressed or inferred clean by these results.

## Remaining installation and release gates

The existing dependency probe checks connectivity and presence of the station table; it does not prove all migrations are current. Aggregate schema readiness remains a separate M11 installation requirement.

Complete native bootstrap bindings remain separate: recoverable local PostgreSQL/Valkey provisioning, existing installation/backup recognition, trusted identities/directories, packaged service configuration/readiness, ports/TLS, actual boot and recovery. Reuse existing setup commands, lifecycle ownership, probes and templates. PostgreSQL/Valkey remain OS-owned dependencies and application services retain the accepted native owner.

The production payload must include required empty directories. Migration recovery still uses /var/azuracast/backups despite the fixture's external data root; configurable installed-path/recovery integration is not qualified here. Unknown clusters or existing dumps must receive explicit state-aware handling. No production service-identity separation or SCRAM-password qualification follows from the shared-UID/local-trust fixture. HTTP middleware, actual decoded broadcasting, mandatory SFTP functional workflows, full installation/upgrade/rollback and representative performance/endurance remain their existing separate gates. Accepted M1–M10 baselines are preserved.

**Recommendation:** review this compatibility evidence, then continue the M11 installed CLI/bootstrap integration gate, beginning with complete payload layout, trusted directory/identity preparation and recoverable database state handling. Keep candidate adoption, security disposition and representative application performance decisions explicit. Do not treat this report as authorization for production deployment or architectural expansion.

## Evidence

Fresh result: /repos/m11-pg-app-resume.mSgdPkgj.tar.gz (SHA-256 726799f9efb748e29a777b8893983df4da0faa90a1791b7cd23b9b1e03f795ab).

Upgrade result: /repos/m11-pg-app-resume.5sHHyHBj.tar.gz (SHA-256 dadd5ce247c978de1ac5956ee5b94035f4e971cda3825b0c735e93bffc7bb0c4).

Workflow/recovery result: /repos/m11-pg-app-resume.z998ymht.tar.gz (SHA-256 7a5a5e1a0a9f79c3e98195255eedcff9a3632acddecc469cdb0c1b0ab611afcc; 56,152,782 bytes). workflow-success contains bounded text/JSON diagnostics, jobs/results, frame/state evidence and original-checkpoint hash ledgers. Original root archives/databases and permissions remain preserved. No production database, new privilege or Git push was used by engineering.
