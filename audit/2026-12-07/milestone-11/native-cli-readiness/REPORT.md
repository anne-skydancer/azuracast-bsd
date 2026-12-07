# M11 native CLI implementation checkpoint — 7 December 2026

The shared CLI implementation and focused native development checks pass. Installed package transactions, operating-system identity separation and actual jail shutdown/startup remain the single administrator-controlled acceptance gate. This is not M11 acceptance or authorization to deploy.

## Source and preserved dependencies

Parent revision: `4c5c62e3c2966e8102a863d97ef9112c3fac9bdb`. Qualification exercised the uncommitted source identified by `source-sha256.json`, not merely that parent revision. This report and manifest are committed with the implementation. Previous milestone evidence and the bootstrap-bindings checkpoint remain unchanged.

The full application run copied current backend/freebsd sources and the already qualified production vendor into a private tree. It used the existing M6 private PHP/PostgreSQL/Valkey/Nginx/FPM profile, M6 media profile, accepted native daemon launcher, and read-only extraction of runtime2 SFTPGo 2.7.6 and Centrifugo 6.10.4. The private ICU relocation adapter remains solely a development-fixture facility. It is not shipped or required by installed runtime2. Runtime2 remains a candidate; prior installed PostgreSQL compatibility evidence is preserved without repetition.

## Demonstrated defects and repairs

* Unattended questionnaire port values in the environment were ignored. Explicit whitelisted question inputs now apply before saved configuration; saved configuration wins. Public ports cannot collide with PostgreSQL, Valkey or internal application listeners. Default station ports remain unchanged.
* SFTP authentication and pre-transfer callbacks bypassed the existing local-storage availability guard. The persisted required-volume fixture reproduced successful login and upload after declared storage loss. Both are now denied, with valid upload restored after availability returns. The repair reuses LocalStorageGuard and SFTPGo synchronous pre-upload/pre-download events. This was volume-identity loss, not an actual mount or physical network outage.
* Native readiness reported success for pending migrations, an unknown migration and an incompatible column. The shared read-only SchemaReadiness observer checks existing migration metadata, ORM mappings and schema differences. All three are now rejected, CLI exits nonzero, and observing readiness does not mutate migration metadata.
* With an existing database role, no database and incorrect retained credentials, provisioning created the database before rejecting authentication. The focused real PostgreSQL helper test reproduced this mutation. Retained credentials are now checked before database creation; denied retries leave the database absent, while the correct credentials finish provisioning. Passwords and existing application data are never reset by retries.

## Completed functionality and results

* 45 shared-bootstrap assertions and four failure-propagation checks pass, retaining original assertions.
* 30 focused native configuration/TLS checks pass: actual Nginx/FPM parser validation, preserved existing configuration on rejection, supplied PEM/key import, matching interrupted import recovery, conflicting key preservation and unsafe private-key denial. Supplied import used a valid self-signed fixture; public CA trust/hostname qualification is not implied.
* Twelve actual SFTPGo workflow checks pass: recursive bulk upload, independent and explicitly shared libraries, foreign absolute/symlink access denial, completed uploads reaching the real catalogue worker, interrupted staged upload, resume, completion rename, temporary-file catalogue exclusion and password rotation denial/validity controls.
* Full private bootstrap starts actual PHP, PostgreSQL, Valkey, Nginx/FPM, SFTPGo and Centrifugo; readiness succeeds, invalid database credentials are rejected, declined reinstall preserves bytes, and confirmed repeat preserves existing application-user records.
* Owned log reopening writes new Nginx log output without replacing Nginx/FPM or changing their generation, while PostgreSQL is stopped. Fixed application-identity newsyslog/cron integration is supplied for installed acceptance. No privileged PID-file broker is introduced.
* All eight NativeServices regression groups pass: identity, manager, manager edges, gates, orphan grace, session, runner probes and worker exit.
* PHPStan level 6 passes for affected backend classes. PHPCS reports no errors and three existing long-line warnings in ProcessManager; formatting repaired five new findings. Shell/Python checks and Git whitespace checks are recorded alongside the source.

## Reproduction

All paths below are in build-bsd. Set `B=/home/anne/.cache/azuracast-qualification/application`, `P=$B/milestone6/profile`, and use a NEW output/fixture directory for every command.

```sh
"$P/bin/php" tests/NativeDistribution/bootstrap_core.php "$B/milestone10/production-vendor/autoload.php" /tmp/NEW-core "$P/bin/php"
"$P/bin/php" tests/NativeDistribution/bootstrap_failures.php "$B/milestone10/production-vendor/autoload.php" after
# The focused configuration fixture must use a short /tmp path (FreeBSD Unix socket path limit).
env LD_LIBRARY_PATH="$P/runtime/usr/local/lib:$P/runtime/usr/local/lib/compat" "$P/bin/php" tests/NativeDistribution/installed_bindings.php "$B/milestone10/production-vendor/autoload.php" /tmp/NEW-focused "$P" "$B/milestone10/bin/daemon-launch"
python3.12 tests/NativeServices/run.py /tmp/NEW-services --php "$P/bin/php" --vendor "$B/milestone10/production-vendor/autoload.php" --launcher "$B/milestone10/bin/daemon-launch"
env LD_LIBRARY_PATH="$P/runtime/usr/local/lib" LD_PRELOAD="$B/icu-data-path.so" AZURACAST_TEST_ICU_DATA="$B/runtime/usr/local/share/icu/76.1" python3.12 tests/NativeDistribution/provision_native.py --profile "$P" --output /tmp/NEW-provision
python3.12 tests/NativeDistribution/bootstrap_native.py --profile "$P" --vendor "$B/milestone11/pg-startup-layout.vb5xf4op/application/vendor" --helper "$B/milestone10/bin/daemon-launch" --go-binaries "$B/milestone11/installed-bindings-development/bin" --output /tmp/NEW-native --icu-adapter "$B/icu-data-path.so" --icu-data "$B/runtime/usr/local/share/icu/76.1" --media-profile "$B/milestone6/broadcast-profile" --skip-storage-interruption
```

Full raw private fixture outputs are retained under `$B/milestone11/installed-bindings-development`. Curated evidence here excludes application configuration, credentials, private keys and SQL data. `native-commands.json` records exact NativeServices invocations. `--skip-storage-interruption` avoids repeating the already demonstrated SFTP denial test; its separate before/after evidence is included.

## Fixture corrections, limitations and next gate

Initial focused invocations omitted the child-PHP argument and used a Unix-socket path exceeding FreeBSD's limit. Corrected invocations passed; these were fixture errors, not application defects. Private initdb requires the existing ICU adapter. An earlier private log-test database restart omitted its port/socket overrides and briefly started its own cluster with defaults; it was stopped. Persistent private PostgreSQL settings now retain isolation across restart, and the final run passed. No infrastructure database was accessed.

The provisioning helper test uses one unprivileged OS identity and a SQL-only postgres owner alias in its newly created cluster. Actual postgres/app identity separation is an installed acceptance obligation. Helper socket/port arguments are trusted launcher inputs; the production launcher fixes the postgres-owned private socket and port 5432.

SFTP replacement protection is the tested client `.filepart` + resume + completion-rename workflow. It does not claim atomic protection for arbitrary direct overwrites. SFTPGo does not advertise posix-rename; the test uses its supported ordinary rename. Existing authenticated-session revocation and key authentication need installed coverage. Raw filesystem operations lacking synchronous pre-hooks require an administrator-owned unwritable mount underlay; callback guards alone cannot promise protection for every SFTP operation.

The bot-blocking option still requires a reviewed bot-blocker configuration; absent rules fail explicitly. Supplied external-CA chains, installed newsyslog/cron, service identities, package upgrade/rollback, actual listeners and jail boot are not established by these development checks. Optional bootstrap web UI remains deferred until the shared CLI path is qualified. Accepted M1–M10 limitations remain in force.

The administrator supplied the exact consolidated boot sequence: `service jail stop azuracast-test`, then `service jail start azuracast-test`, on Gatekeeper. The batch must reacquire JID, capture pre/post identity, shutdown/startup logs and application/service/audio readiness, preserve exclusion from automatic host startup and target no other jail. No restart was requested during development.

Next: freeze exact source/artifacts without constructing packages; prepare one administrator-controlled package-build/install/bootstrap/service/SFTP/audio/upgrade/recovery/jail-startup acceptance batch. No standalone preliminary administrator precheck gate, Git push, production operation or privilege expansion is authorized.
