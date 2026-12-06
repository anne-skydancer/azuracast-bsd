# Installed PostgreSQL phase1 — resumed attempt review

Archive SHA-256: 726799f9efb748e29a777b8893983df4da0faa90a1791b7cd23b9b1e03f795ab, 17,695,949 bytes. Copied evidence reviewed without executing archived code or database payloads; original root evidence remains unchanged.

## Candidate compatibility results established

The fresh database branch completed all 20 distinct assertion labels, including the actual non-superuser PostgreSQL DBAL connection, pg_jit_available()=false, refusal to baseline an existing schema, all current migrations, valid 36 ORM mappings and empty schema-diff. The captured catalog records 8 migration versions, 38 public tables, 363 constraints, 125 indexes and one extension. These are observed catalog counts, not a claim that every constraint was independently attacked.

Actual ORM user persistence, bound scalar/JSONB/microsecond ingestion, conflict-ignore, rollback of preceding mutation on unique violation, connection use after rollback, repeated real application --bootstrap setup, user/onboarding preservation, repeatable default storage metadata, application dump/restore and atomic invalid restore passed. Expected deliberate SQL errors belong to negative controls. Physical audio, HTTP middleware, production performance and complete native bootstrap are outside these results.

## Upgrade branch and installation prerequisite

The upgrade branch created the accepted initial schema and persisted its sentinel user. The real migrate command then returned failure at its pre-migration backup stage: cwd /var/azuracast/backups does not exist. Source AbstractDatabaseCommand::saveOrRestoreDatabase uses StorageLocation::DEFAULT_BACKUPS_PATH; freebsd/integrated/05-local-storage.sh already prepares this directory for installation. The disposable fixture omitted that existing prerequisite. This is not a demonstrated LLVM-disabled PostgreSQL incompatibility. The command refused to continue without its recovery backup, preserving the migration failure boundary.

The fixed migration-recovery backup path does not follow the fixture's AZURACAST_DATA_DIR. Record that installed configuration/recovery path concern as a separate M11 gate; do not silently claim path relocation is qualified. This resume supplies the current standard directory only inside azuracast-test. It does not redesign bootstrap or introduce a parallel production provisioner.

## Cleanup and next action

Installed 75-package inventory is unchanged. The private server stopped successfully, pg_ctl subsequently returned 3 and postmaster.pid is absent. Both earlier runs and full copied evidence remain preserved.

resume-backup-directory.sh checks installed/source identities, prepares only a new empty standard backup directory for the password-disabled m11pgqual fixture account (no recursive ownership changes or deletion), and reruns the unchanged PHP upgrade assertions in a new private cluster. It refuses unexpected existing directories or backup contents rather than restore them blindly. The original PHP assertions and original runner remain byte-identical; a versioned runner selects only upgrade. The already successful fresh branch is not repeated. The archive includes the owned fixture backup directory so a failed migration's recovery dump is preserved.

Native shell syntax and rejection of unprivileged execution pass for the prepared resume. Its installed execution remains pending administrator intervention. Concurrent queue/feedback/reconciliation, outage/retry, interrupted application setup, full native installation and representative application performance remain outstanding.
