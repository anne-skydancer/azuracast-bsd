# M11 preservation snapshot correction — 8 December 2026

The qualifier used Doctrine's default `doctrine_migration_versions` instead of the application's configured `app_migrations`. The corrected wrapper resolves `ConfigurationLoader` from the actual application container and passes its `TableMetadataStorageConfiguration` into the read-only reader. Both identifiers are quoted through the actual DBAL connection. This is a qualification-tool repair; application/runtime/packaging payloads and the two completed package archives do not change.

The source defect is verified, and its missing-table failure was reproduced on a genuinely migrated PostgreSQL database. The first fatal text from the installed attempt remains root-private; this report does not claim that unseen text was read.

## Executed focused functional proof

Authoritative command, ordinary UID1001 on build-bsd:

```
cd /repos/azuracast-bsd
python3.12 build/qualification/m11-package-transactions/run_snapshot_functional.py
```

Final run: `/home/anne/.cache/azuracast-qualification/application/milestone11/snapshot-functional.8vyclvo1`.
Real application DI, production vendor, migrations through `Version20261205000400`, ORM-created user and16 storage rows. All six table queries, schema/constraint/index/migration queries and database-size call executed. The four remaining queried tables were empty but had the actual migrated schema; no claim of broadcasting qualification is made.

Passed: legacy hardcoded query missing-table reproduction; configured migration identifiers; stable configuration/schema hashes; complete result shape; storage usage changes observed separately; storage configuration mutation detected; exception rollback and connection recovery; PostgreSQL read-only writes rejected with unchanged user; active caller transaction rejected without rolling it back; foreign identity denied before transaction.

New diagnostics expose only a bounded static stage/code, public exception class and SQLSTATE. A real missing-table query containing a private marker proves the capsule does not reveal the marker. The Python caller was exercised under isolated mode using its actual snapshot function: validated safe failures are saved even on nonzeroexit; unknown, duplicate-field, oversized or extra-field output remains private. No messages, SQL, DSN, trace or credentials are curated.

The installed wrapper still enforces the named jail, application UID1002, ten accepted protected files and exact installed database identity. Tests import only its read-only query core; they do not spoof those guards.

## Environment and interpretation

FreeBSD15.1-RELEASE-p8. Private PostgreSQL18.7 test binary SHA256 `674c8ea93df7bae874d2645b495eed3670ad972aa0fbbaf6760f03e4983c3815`; PHP SHA256 `d849a17ad2a0c1d38c8ff58ab11929603c6b09e21798d8b43712b4830255e30b`. The private PostgreSQL profile and its existing ICU adapter differ from installed runtime2. This tests query/API/schema correctness, not installed-runtime performance or renewed dependency acceptance. Server PID76364 exited0; no TCP listener. Only this fixture's owned process was stopped. No live service, installed database, package or jail was changed.

## Remaining transaction scope

Reuse all113 exact protected archives already staged at `/var/db/m11-transactions-inputs.VRh8kKAC`, including the two successfully constructed corrected packages and old reference. No constructor, old var/tmp traversal, dependency reinstall, bootstrap, fixture creation or jail cycle is needed. A new review-only one-attempt continuation binds all three consumed attempts and the exact third terminal result before admitting any new execution. Actual private archive readability and current installed-state preservation are fail-closed gates before stopping the application.

The proposed transaction remains corrected base → same-source _1 upgrade → corrected base final. Each transaction retains exact payload/metadata checks, original readiness, four decoded listeners, persisted-history progress and source-defined immutable data/schema preservation. Private backups precede changes. No automatic retry, data restore or marker reset. This proposal is not permission to execute.

No user action is required during preparation. The coordinator independently reviews the frozen handoff before requesting fresh approval/authentication.
