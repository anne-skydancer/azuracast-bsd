# Milestone 5A — PostgreSQL and isolated application readiness

Date: 4 December 2026. Status: **complete within the readiness qualification below;
stop for review before Milestone 5B**. PostgreSQL is the sole supported production
database backend. This is not a production deployment or full application-to-engine
broadcast qualification.

## Authority and preserved work

FreeBSD is authoritative; Windows receives the reviewed mirror. The corrected
`audit/2026-12-03/PROJECT-DIRECTIVE.md` continues to govern the project. M1–M4 and
the upstream/storage assessment remain in force; their investigations were not
restarted. Required storage still defaults to the integrated jail's own tree.
Optional ZFS backing and remote adapters remain optional.

Accepted M4 commit: `2024cbdb76e3384643787cc6a7169e6407883983`. Engine source and
all M4 audit evidence are unchanged. The native release binary matches its M4
recorded SHA-256:
`f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224`.
The accepted 16 native broadcast checks, 110 Rust tests and 22 process checks remain
the functional baseline within their original documented scope. They were not
reclassified as PHP integration tests or unnecessarily repeated. No Rust/audio
engine changes, production changes, escalation or deployment occurred.

The native source was qualified on the M5A working branch based on M4, before
committing this bundle. `source-hashes.json` binds the tested working-tree bytes
(including new source files) to the resulting commit. The pre-existing
`tests/Broadcast/.gitignore` line-ending difference was left unstaged. The existing
Composer lock's package versions remain unchanged; its intentional changes are the
new PDO PostgreSQL platform requirement and matching Composer content hash.

## Implemented source changes

Paths are relative to the repository root; the authoritative checkout is FreeBSD.

| Area | Exact source paths | Result |
| --- | --- | --- |
| Production connection | `backend/config/services.php`, `backend/src/Environment.php`, `backend/src/AppFactory.php` | `pdo_pgsql`, UTF-8, PostgreSQL platform, `POSTGRES_HOST/PORT/DB/USER/PASSWORD`; rejects legacy `MYSQL_*` configuration and preserves literal database passwords through environment loading. |
| Frozen schema | `backend/src/Entity/PostgresMigration/Version20261204000100.php`, `backend/src/Entity/PostgresMigration/baseline-schema.json` | Validated current-schema baseline; empty databases only; historical `backend/src/Entity/Migration` namespace is inactive. No historical migration translation or legacy-data importer. |
| Native mapping details | `backend/src/Doctrine/Platform/PostgresPlatform.php`, `backend/src/Entity/AuditLog.php`, changed entity index/unique attributes | Stable six-digit UTC timestamps, quoted audit `user`, schema-wide unique index names. Full changed-file hashes accompany this report. |
| Query portability | `backend/src/Doctrine/Functions/Random.php`, `backend/src/Entity/Repository/StationPlaylistMediaRepository.php`, `StationQueueRepository.php`, `StationScheduleRepository.php`, affected controllers/repositories/sync tasks | PostgreSQL booleans and `RANDOM()` for DQL playlist ordering; native data/query checks below. |
| Ingestion | `backend/src/Doctrine/PostgresIngest.php`, `backend/src/Entity/Repository/ListenerRepository.php`, `backend/src/Sync/Task/RunAnalyticsTask.php` | Bound inserts replace MySQL `LOAD DATA`; conflict-ignore is PostgreSQL `ON CONFLICT DO NOTHING`; listener/analytics transactions retained. No throughput optimization or performance claim. |
| Database commands | `backend/src/Console/Command/AbstractDatabaseCommand.php`, `MigrateDbCommand.php`, `RollbackDbCommand.php`, `Backup/BackupCommand.php`, `Backup/RestoreCommand.php`, `Debug/OptimizeTablesCommand.php`, `Internal/UptimeWaitCommand.php`, `Dev/GenerateDbFixtureCommand.php` | `pg_dump`/transactional `psql`, fresh migration and failure propagation, retained recovery backup on migration failure, explicit unsupported downgrade/legacy-fixture generation, native vacuum/readiness. |
| Dependencies | `composer.json`, `composer.lock`, `freebsd/webapp/00-packages.sh` | Declared `ext-pdo_pgsql`, PostgreSQL client tools; locked package versions unchanged. |
| Native setup | `freebsd/install.sh`, `freebsd/integrated/05-local-storage.sh`, `10-provision-db-local.sh`, `freebsd/jail.conf.d/integrated.conf.tmpl`, `freebsd/webapp/configure-db.sh`, `write-db-env.php`, `rc.d/azuracast` | Integrated local PostgreSQL, package-native `postgres` service account, private IPC template, SCRAM/peer provisioning, quoted mode-0600 configuration, native PostgreSQL boot prerequisite. No MySQL data directory is created. Existing state is not removed. |
| Retired entry points | `backend/src/Installer/Command/InstallCommand.php`, `freebsd/mariadb/00-install.sh`, `freebsd/mariadb/10-provision-db.sh` | Legacy Docker/MySQL and distributed MariaDB provisioning fail closed; historical material is retained and labelled. No transitional database architecture was expanded. |
| Isolated integration settings | `backend/src/Environment.php`, `backend/src/Radio/Backend/StreamEngine.php`, `backend/src/Radio/Configuration.php`, `backend/src/Service/ServiceControl.php` | Configurable engine binary, internal API URL, service user and Supervisor socket; native PostgreSQL is not exposed as a Supervisor-managed service. Defaults remain general product defaults. |
| Repeatable qualification | `tests/Application/provision_native.py`, `run.py`, `bootstrap.php`, `repository_checks.php`, `web_ready.py`, `health.php`, `verify_native.py`; updated `tests/Storage/test_local_defaults.py` | Real native PostgreSQL/application readiness; staged administrator recipes only; no fixture HTTP callback server or audio pipeline. |

See `freebsd/POSTGRESQL.md` for the supported database contract and administrator
workflow, and `tests/Application/README.md` for development-only cache provisioning.
Older installation narratives are explicitly marked historical instead of being
silently treated as PostgreSQL deployment instructions.

## Native qualification results

Final passing run: `app-1831vmtd`. Environment: FreeBSD 15.1-RELEASE-p7 amd64,
unprivileged UID 1001. Official extracted packages: PostgreSQL 18.7, PHP 8.5.13,
nginx 1.30.8, Valkey 9.1.3, Supervisor 4.3.0; exact package revisions and hashes
are in `package-identities.json`.

The administrator restarted the existing build jail with private SysV IPC enabled.
PostgreSQL initialization then succeeded. No host/jail changes were made by the
build account. Private package relocation also needed a cache-only ICU public
API data-path helper, now reproduced by the provisioning script. Neither detail
changes production PostgreSQL or adds a product runtime dependency.

The database had its own fresh 0700 data/socket directories and configurable private
port. It listened on a Unix socket only; no TCP listener or infrastructure database
was used. The application role had no superuser, create-database or create-role
privileges. The separate web/cache ports were ephemeral loopback listeners. All
owned test services shut down; the PostgreSQL exit status was 0.

| Acceptance area | Native result and evidence |
| --- | --- |
| Fresh baseline and safety | Actual `azuracast:setup:migrate` succeeds; repeat reports up to date; baseline rejects a pre-existing nonempty schema; legacy database settings are rejected. `qualification-native.txt`. |
| Current schema | All 35 mappings validate; no update DDL except the deliberately external Doctrine migration metadata table. `schema-diff.json` is empty. |
| Application persistence/types | Real user persisted; bound boolean/null/Unicode/JSON payload/microsecond inserts; conflict ignore; ORM offset-to-UTC microsecond round trip; enforced station foreign key. |
| Recovery | Actual application `dumpDatabase`/`restoreDatabaseDump` methods restore the user through `pg_dump`/`psql`. Deliberately invalid SQL rolls back its preceding delete atomically. Full ZIP backup workflows are not claimed. |
| Repository readiness | Random, shuffle and sequential playlist queues, scheduled-item boolean joins, repeated active-listener updates and listener-end updates pass. Actual analytics task ingests hourly/daily data including station-null aggregate rows. |
| Native engine boundary | PHP-generated TOML passes `--check-config -` through the accepted M4 release binary. This starts no broadcast pipeline. |
| Actual HTTP processing | `/api/status` returns 200. Missing/invalid adapter keys return 400. A valid station key reaches actual DJ authorization, which returns 200 with `allow:false` for a nonexistent DJ. `http-results.json`. This is not positive live-DJ qualification. |
| Private supporting processes | Actual application Supervisor client sees nginx, PHP-FPM and Valkey RUNNING; actual application cache read/write succeeds through the enabled Redis adapter. `application-health.json`, `supervisor-native.txt`. |
| Source/config/dependencies | Changed PHP and shell syntax checks pass; Composer manifest/lock/platform validation passes. Five local-default regressions and staged credential/configuration/retirement checks pass. `static-native.txt`. |
| Static analysis/style | Targeted PHPStan level 6 passes for the new platform/function/ingestion/migration classes. PHPCS has zero errors and three pre-existing long-line warnings in `StreamEngine.php`; those warnings remain explicit. `phpstan-native.txt`, `phpcs-native.txt`. |
| M4 preservation | Engine source, M4 audit tree and recorded release binary hash match the accepted baseline. `baseline-preservation.json`. |

`development-attempts.json` identifies the passing run and earlier development
attempts. Earlier IPC failures and schema/runtime/harness corrections are not
passing qualification evidence. Selected original blocker and historical concern
evidence are retained separately; generated DB directories, runtime packages,
private fixture keys and credentials are excluded from this bundle.

## Concern investigation and outstanding integration blockers

The same three observations were characterized first against immutable accepted
M4 source using already available private legacy tools, then against the actual
PostgreSQL application. That historical comparison made no legacy production
architecture changes. `concerns-accepted-native.txt` and
`concern-source-hashes.json` identify the historical evidence; current observations
are in `qualification-native.txt`.

1. **Feedback retries lack an application acknowledgement identity.** First
   feedback succeeds and creates one history row; repeating the same payload throws
   `Song is not different from current song.` History count remains one in this
   case. It does not demonstrate duplicate rows in this simple retry. The engine
   sends `X-Engine-Event-Id` (`engine/src/callbacks.rs:120–131`), but
   `backend/src/Controller/Api/Internal/EngineCallbackAction.php` does not consume
   it and `backend/src/Radio/Backend/Command/FeedbackCommand.php:79–95` rejects a
   same-song retry. A successful commit with a lost response therefore has a
   mismatched acknowledgement contract. Cross-process/restart identity, event
   scope and response replay need a deliberate contract before a corrective change.
2. **Queue selection has a claim window.** Two real reads before post-annotation
   return queue ID 1. `backend/src/Entity/Repository/StationQueueRepository.php:159`
   selects an unsent row, while `backend/src/Radio/AutoDJ/Annotations.php:288` marks
   it sent later. This establishes a selectable window, not a simultaneous HTTP
   race result or a measured duplicate-broadcast incident. Qualify overlapping
   native workers before choosing an atomic PostgreSQL claim or other narrow fix.
3. **Foreign feedback IDs can persist a cross-station link.** Calling the actual
   feedback command for station A with station B's media/queue IDs succeeds and
   leaves station A's `current_song` pointing to history owned by station B. The
   persisted join is recorded, not just an in-memory object observation.
   `FeedbackCommand.php:89–123` loads media/queue IDs globally without validating
   their relationship to the authenticated station; playlist-ID loads at
   lines 109–112 and 129–132 need the same review. This is command-boundary
   evidence, not an HTTP exploit demonstration. Any correction must preserve
   legitimate media sharing through a station's authorized storage location.

No corrective changes to these three behaviors are included in 5A. PostgreSQL
boolean portability in the queue repository is not a concurrency fix. They are
review blockers for trusted application-to-engine qualification, not evidence
for an audio-engine rewrite.

## Review boundary and next milestone

Review 5A before starting 5B. Recommended next step is a narrow 5B integration
contract/guard milestone: define feedback retry acknowledgement identity (including
engine restarts), station ownership checks compatible with shared storage, and
real multi-worker queue-consumption acceptance tests. Establish failing native
application/HTTP cases, then make the smallest justified application/PostgreSQL
changes. Preserve M4 engine behavior and replay its broadcast checks when actual
integration changes justify doing so.

Then qualify real engine-driven playlist/scheduler decisions, track requests,
positive/negative DJ authorization, start/stop/restart of station processes,
now-playing/history updates and feedback recovery. Production legacy-data import
remains separate. Privileged fresh-jail installation/boot, complete backup archives,
all administration/UI queries, deployment packaging and sustained performance
remain unqualified by 5A. PostgreSQL collation/case semantics and any plugin SQL
must be included in broader application coverage rather than presumed equivalent
to MySQL. Supervisor's permanent replacement is still an architectural decision,
not a condition of this temporary integration environment.

Nothing in this report authorizes production changes or progression into 5B.
