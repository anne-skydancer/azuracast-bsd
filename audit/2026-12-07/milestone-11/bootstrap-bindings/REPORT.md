# M11 installed bootstrap bindings — development checkpoint

FreeBSD is authoritative; Windows is the receiving mirror. This checkpoint connects the shared console bootstrap to actual application operations. It is not M11 acceptance, installed-package qualification or production deployment approval.

## Implemented

- `backend/bin/bootstrap` loads the console without first constructing the database-backed application. It rejects root/mismatched identities before Composer loading. The existing questionnaire, installation recognition, journal and invocation lock remain authoritative.
- `Bootstrap/NativeOperations.php` observes local PostgreSQL authentication and least-privilege role properties, and Valkey. Missing infrastructure produces a fixed exit 75 with retained configuration/progress. It does not initialize an OS-owned cluster or grant privileges.
- Schema initialization invokes the existing `azuracast:setup --bootstrap`. Migration and ORM readiness use the accepted checks: current migration versions, valid mappings, and no schema differences except Doctrine's expected proposal to drop its non-ORM `app_migrations` metadata table.
- `Bootstrap/NativeConfiguration.php` renders the existing FreeBSD Nginx, two FPM pools, SFTPGo and Centrifugo templates into application-owned data. Native Nginx/FPM parsers run before activation. Failed validation restores previous configuration files. Centrifugo's API/admin listeners bind loopback.
- Services use the accepted typed `azuractl`/daemon(8) lifecycle, including its shutdown fencing. Readiness separately observes authenticated dependencies, schema, storage, private configuration ownership, owned HTTP and owned SFTPGo/Centrifugo listeners.
- Fresh TLS fallback creation, supplied PEM/key matching, provided chain links/validity and private key permissions are checked. Existing certificates, including the legacy `storage/acme` location, are preserved. Existing ACME issuance/renewal remains the application implementation.
- Selected data roots now also select the initial backup directory and migration dump directory. Existing persisted backup storage definitions are not retargeted. A leftover migration dump in an explicitly selected native layout stops for explicit recovery instead of silently restoring old data. Legacy profiles retain their accepted behaviour.
- Installed cron does not initialize lifecycle state before bootstrap completion. This prevents a scheduled invocation from turning an empty installation into apparent existing data.

## Administrator-only integration sources

`freebsd/distribution/azuracast-bootstrap.sh` is a short-lived explicit administrator entry point. It runs application code after dropping identity, reconciles only a marked dedicated PostgreSQL 18 cluster and local Valkey through their native rc services, and resumes the shared coordinator. It does not install packages. Unknown clusters, partial initdb data, unexpected role privileges and invalid existing credentials stop without replacement/reset.

The isolated `postgresql-provision.php` helper runs as the PostgreSQL OS identity, loads no Composer/application/plugin code, accepts bounded JSON data and supports only the fixed local `azuracast` database/role. Credentials are not put in arguments or evaluated by a root shell. Existing passwords and data are not reset. Actual administrator execution is outstanding; unprivileged denial and syntax checks do not qualify root provisioning.

The distribution rc, CLI wrapper, account-only package hook and cron definition are source integration inputs. Package installation does not initialize a database, enable application services or publish a listener. Successful explicit administrator bootstrap enables the normal rc entry. Boot does not run schema migrations or certificate setup.

## Demonstrated defects and repairs

1. SFTPGo 2.7.6 terminated because its default relative email-template path did not exist, despite its HTTP interface being disabled. Its installed configuration now selects the resources supplied by the existing native SFTPGo package at `/usr/local/share/sftpgo`. The private integration extracted that same package's resources; no dependency was added.
2. The inherited migration dump path ignored the selected native data root; its retry logic could silently restore a leftover old dump. Native paths and explicit recovery refusal now prevent that behaviour.
3. Cron could create service-state before the initial bootstrap and contaminate fresh-install recognition. The installed CLI scheduler now remains read-only until bootstrap completes.

## Focused native results

- Accepted shared bootstrap core: 45 assertions passed, including console/defaults, preservation, interruption and concurrency.
- Accepted failure controls: four checks passed.
- New binding checks: 19 passed, including real Nginx/FPM parsing, private file modes, retry credentials, recovery-dump preservation, TLS identity/legacy paths, invalid-chain denial, configuration rollback, pre-bootstrap cron and denied administrator/helper invocation.
- Full private application run: shared bootstrap, all required service readiness, SCRAM authentication and invalid-password denial, declined repeat without configuration mutation, explicit repeat preserving an existing user record, current schema and orderly application/PostgreSQL/cache shutdown passed.

The full private run initializes empty synthetic infrastructure and no stations. It does not establish decoded listener playback, SFTP workflow correctness, actual root privilege dropping, installed rc behaviour or jail startup. Accepted earlier broadcasting evidence remains unchanged.

This development run uses the accepted private development binaries, local synthetic databases, private ports and the existing ICU relocation adapter. That adapter is a development-fixture requirement only. The already completed installed LLVM-disabled PostgreSQL compatibility evidence continues to establish its separate standard-path compatibility scope; this run neither replaces nor repeats that qualification.

Reproducible commands, dependency/binary hashes, source hashes and results accompany this report. Credentials, databases and complete raw service logs remain in the private qualification cache and are excluded from Git.

## Remaining work before the single installed acceptance batch

Complete the distribution payload and dependency/security integration, package-controlled account/rc/cron installation, log rotation/reopening, upgrade/rollback/recovery procedure, and optional web presentation over the same bootstrap. The bot-blocking option currently requires a reviewed native blocker configuration; it fails explicitly rather than claiming protection when none is installed.

Default HTTP/HTTPS ports remain 80/443. Unprivileged services require an administrator-approved binding arrangement for those ports. No host/jail port policy was changed by this work. The acceptance procedure must state the chosen arrangement or explicitly qualify custom unprivileged ports and record the default-port prerequisite.

The installed acceptance is one consolidated administrator-controlled batch in `azuracast-test`, including package installation, bootstrap/recovery/preservation, actual listener evidence, SFTP workflows and actual jail shutdown/startup. On Gatekeeper the administrator supplied `service jail stop azuracast-test` and `service jail start azuracast-test`; reacquire JID and capture pre/post identity, startup logs and readiness. Preserve exclusion from automatic host startup. No restart has been requested or performed.

No production changes, package installation, additional account privileges, Git push, Lua work or subsequent milestone work occurred.
