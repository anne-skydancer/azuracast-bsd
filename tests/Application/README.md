> This documents the accepted 5A readiness scope. Current 5B integration and correctness repairs are documented in [ApplicationBroadcast](../ApplicationBroadcast/README.md) and its [review](../../audit/2026-12-04/milestone-5b/REVIEW.md). The historical 5A findings below are retained for context.

# Milestone 5A native application readiness

The accepted Milestone 4 broadcast baseline remains
`2024cbdb76e3384643787cc6a7169e6407883983`. Engine source and accepted broadcast
evidence remain unchanged. This harness qualifies PostgreSQL/application readiness;
it does not start the audio pipeline or replace engine callbacks with fixtures.

## Native unprivileged workflow

From the authoritative FreeBSD checkout, with a writable cache outside the repo:

```sh
python3.12 tests/Application/provision_native.py "$HOME/.cache/azuracast-qualification/application"
python3.12 tests/Application/verify_native.py "$HOME/.cache/azuracast-qualification/application"
python3.12 tests/Application/run.py "$HOME/.cache/azuracast-qualification/application" \
    --vendor /absolute/path/to/locked/vendor/autoload.php
```

`provision_native.py` fetches verified official packages and extracts them without
install scripts, system account creation or service registration. Cached package
hashes are checked on replay. The PHP wrapper and extension configuration are
private. The public ICU data-directory API needs a small cache-local preload helper
because relocated FreeBSD packages retain their original `/usr/local/share` data
path. This is a test-runtime relocation detail; PostgreSQL itself is unmodified.
Composer dependencies are reused from the locked external vendor cache; no package
versions were updated by 5A.

The administrator must already have enabled a private jail IPC namespace
(`sysvshm=new`, `sysvsem=new`, `sysvmsg=new`). The build account stays unprivileged.
The earlier IPC blocker was resolved by the administrator restarting the existing
build jail; no infrastructure changes are made by these scripts.

`run.py` refuses a deployment `azuracast.env`, discards inherited database settings,
creates a fresh 0700 run/data directory and Unix-socket directory, and starts only
its owned PostgreSQL process. TCP listening is disabled. Local trust is restricted
by the private socket directory; the application uses a non-superuser database
owner. `--port` is configurable; the default selects an unused high port. It never
connects to infrastructure or production databases. `--vendor` overrides the
external cache path.

The application bootstraps in development mode using its actual DI definitions,
metadata, console migrations, repositories and radio commands. Assertions cover:

- Frozen baseline execution, existing-database refusal and repeat migration.
- 35 mappings with no schema drift, user persistence, bound types and conflict handling.
- Application database backup/restore and atomic failure of invalid restore SQL.
- Random/shuffle/sequential playlist queries, schedule joins, listener update/end,
  and actual hourly/daily analytics ingestion.
- Actual PHP-generated engine config checked by the accepted native release binary.
- Real nginx/FPM HTTP handling and adapter-key authorization with private Valkey.
- Actual application Supervisor/cache clients against private temporary services.

`web_ready.py` creates private nginx/FPM/Valkey configurations and runs them under
a private Supervisor instance with a 0700 Unix control socket. HTTP and cache ports
are ephemeral loopback ports. It stops those owned processes before the runner
stops PostgreSQL. There are no system rc calls or audio broadcasting processes.
The HTTP check is a narrow negative DJ authorization test, not successful live DJ
broadcast qualification. PHP state is real; no repository/DB/command mocks are used.

`verify_native.py` lints changed PHP/shell files, validates the Composer lock and
runtime platform, stages storage/configuration under a disposable directory, checks
special-character credential round trips and retired-entry-point refusal, runs the
local-default regressions, and checks that M4 engine/evidence bytes are unchanged.
The test runtime needs the already-built M4 release engine for config verification.

Run logs/data remain in the external cache. Do not copy fixture credentials or
entire database directories into the repository. The audit contains selected logs,
source/package hashes and a review. All incomplete qualification attempts remain
in the private cache; the review identifies the final passing run.

## Concern characterization

`bootstrap.php` deliberately characterizes three existing issues on PostgreSQL:
repeat feedback after commit, a selectable queue claim window, and foreign-station
feedback IDs creating a persisted cross-station history link. These diagnostics
are isolated from production, and no corrective changes to those behaviors are
claimed. Two sequential reads prove the claim window; they do not prove a full
simultaneous HTTP race. The ownership check is at the authenticated command
boundary; it is not an HTTP exploit demonstration.

For immutable historical comparison only:

```sh
python3.12 tests/Application/diagnose_accepted.py <external-cache> <existing-legacy-runtime-cache>
```

This extracts accepted commit `2024cbdb7` outside the checkout and reuses the already
available private legacy tools solely to characterize its unchanged behavior. It
does not maintain a transitional production database backend. Historical evidence
is included separately from the native PostgreSQL results.

## Stop point

5A ends at isolated application readiness. Engine-driven next-song selection,
scheduled transitions, real requests, station process lifecycle and full now-playing
feedback integration belong to 5B. Feedback acknowledgement/idempotency, queue
claiming and cross-station authorization require review before that qualification.
No broader audio-engine or Supervisor architecture decision follows from 5A.
