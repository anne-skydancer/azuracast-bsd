# Native PostgreSQL database contract

PostgreSQL is the sole supported production database for AzuraCast-BSD. The native
qualification uses PostgreSQL 18 and PHP 8.5 with `pdo_pgsql`. MariaDB/MySQL production
configuration is rejected. Historical MySQL migrations, fixtures and Docker assets
remain historical references; they are not an upgrade or deployment path.

The default installation is one integrated jail. PostgreSQL data defaults to
`/var/db/postgres/data18`; station media, recordings, podcasts and shared application
state remain under the jail's own filesystem tree. No external storage pool is
required. Optional ZFS backing or remote storage adapters do not alter this database
contract or station storage-location ownership rules.

## Administrator provisioning

The host administrator must provide a private System V IPC namespace for the jail:
`sysvshm=new`, `sysvsem=new`, `sysvmsg=new`. The integrated jail template declares
these settings. The unprivileged application account cannot set them. This is a
jail prerequisite, not authorization for the application to change host settings.

The guided `freebsd/install.sh` supports integrated mode only. Its database setup:

1. Installs `postgresql18-server`, `postgresql18-client` and `php85-pdo_pgsql`.
2. Prepares jail-local directories through `integrated/05-local-storage.sh`.
3. Runs `integrated/10-provision-db-local.sh` as the jail administrator. Supply
   `AZURACAST_DB_PASSWORD` through the environment; optional name/user overrides are
   `AZURACAST_DB_NAME` and `AZURACAST_DB_USER`. `POSTGRES_DATA` and `POSTGRES_PORT`
   default to the paths/port above and 5432. The script refuses an existing cluster.
4. Uses native `rc.d postgresql` with the package's `postgres` service account,
   loopback-only TCP, local peer authentication and SCRAM passwords for TCP.
   The application owns its database and has no cluster administration privileges.
5. Writes application settings with `webapp/configure-db.sh --local` after Composer
   installation. Its PHP writer preserves other environment keys, removes obsolete
   `MYSQL_*` keys, validates quoting and writes mode 0600. It never contacts a DB.

Required application keys in `azuracast.env`:

```dotenv
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_DB=azuracast
POSTGRES_USER=azuracast
POSTGRES_PASSWORD="administrator-supplied password"
```

These are example defaults, not credentials. The connection also supports an
administrator-configured Unix-socket directory as `POSTGRES_HOST`. Keep the native
rc startup reachability settings `azuracast_db_host` and `azuracast_db_port` aligned
when changing host/port. PostgreSQL runs as a native service, outside Supervisor.
Supervisor remains temporary for application/engine integration qualification.

## Schema and recovery

The active Doctrine migrations are under
`backend/src/Entity/PostgresMigration`. `Version20261204000100.php` applies the
frozen, validated current-schema `baseline-schema.json` to an empty database. It
excludes only Doctrine's `app_migrations` metadata table from the emptiness check.
It does not replay the MySQL migration chain or generate DDL from mutable metadata
at installation time. Future schema changes require new PostgreSQL migrations.

The qualification validates all 35 entity mappings and checks the frozen schema
against those mappings. PostgreSQL index names are table-prefixed, the audit `user`
column is quoted, booleans use SQL boolean expressions, random playlist ordering
uses `RANDOM()`, and UTC timestamps use six fractional digits. DBAL does not
introspect timestamp precision, so the platform uses one consistent six-digit
native declaration, including analytics timestamps.

The application's database backup/restore primitives use `pg_dump` and `psql`
with argument arrays and passwords in the child environment. Restore uses
`ON_ERROR_STOP` and a single transaction. Migration failure returns failure even
if emergency restore succeeds; the migration backup is retained on failure.
Automatic release downgrade is unsupported: restore an explicitly validated
PostgreSQL backup with a compatible application release instead. Legacy data
migration is a separate responsibility. Never point the baseline at an existing
legacy installation.

## Qualification boundary

See `tests/Application/README.md` and the Milestone 5A review under
`audit/2026-12-04/milestone-5a`. Native isolated database/application readiness is
qualified. The privileged installer, boot/reboot of a newly deployed jail, complete
backup archives, all UI workflows and sustained production load have not been
qualified by 5A. The installer recipes are administrator-facing implementation,
not evidence that a production deployment occurred. Development package relocation
helpers are described only in the test documentation and are not production
requirements.

## Milestone 5B integration addition

`Version20261204000200.php` adds the station-scoped engine feedback receipt table
and its PostgreSQL primary/foreign-key constraints. The frozen 5A baseline is
unchanged. Authenticated engine feedback now requires `X-Engine-Event-Id`;
identical acknowledged retries succeed without adding history. Queue claiming uses
PostgreSQL transactions and row locks. Station media authorization follows the
station's media storage location, preserving explicit sharing.

The one-station sequential local MP3 slice is qualified in
`audit/2026-12-04/milestone-5b/REVIEW.md`. This adds no production deployment or
broader lifecycle qualification; the earlier installation/backup limits still
apply. The accepted engine and standalone M4 control remain unchanged.
