# Installed PostgreSQL compatibility — fresh and upgrade phase results

Upgrade evidence SHA-256: dadd5ce247c978de1ac5956ee5b94035f4e971cda3825b0c735e93bffc7bb0c4. The root phase and PHP test return 0; owned PostgreSQL shutdown returns 0, subsequent pg_ctl status is 3, and no postmaster.pid remains. The 75-package inventory is unchanged. The migration recovery dump is absent after successful upgrade.

All 22 distinct upgrade assertion labels pass. The earlier fresh branch's 20 labels remain valid and were not repeated. The upgrade creates the accepted first baseline, persists its user, applies all 8 migrations and retains the user. Both fresh and upgrade produce 36 valid mappings and empty schema diffs. Their ordered table, constraint, index and extension catalogs are identical, and migration-version lists match. Migration execution timestamps are intentionally not compared.

Both branches verify the actual installed no-JIT server and non-superuser DBAL role, ORM persistence, bound types/JSONB/microseconds, conflict-ignore, rollback and subsequent connection use, repeated real application setup preserving user/onboarding/default storage metadata, application dump/restore and atomic invalid restore. These are native /usr/local package paths without the private ICU adapter. Expected unique/invalid-restore SQL errors are controlled negative cases, not a clean-error-log claim.

The plugins fixture omission and standard pre-migration backup-directory prerequisite are documented in the preceding attempts. This success used the unchanged PHP assertions; only the required directory preparation and upgrade-only selection changed. The fixed migration backup path's relationship to external data-root selection remains a separate M11 installed configuration/recovery concern.

This establishes the initial schema/ORM/setup compatibility phase only. Concurrent queue/feedback/reconciliation, outage/recovery and recovery from an actual failed setup checkpoint remain to be tested. Complete native bootstrap bindings, installed services/boot, production performance and advisory assessments remain separate gates. Runtime2 has not replaced the accepted package baseline.
