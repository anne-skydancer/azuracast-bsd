# Native services and M11 handoff

M10 replaces active Supervisor control with the nonresident `backend/bin/azuractl` utility and the same PHP lifecycle classes used by authenticated application controls. Its administrative pattern follows the pinned ISC Kea study in `audit/2026-12-05/milestone-10/KEA-PRECEDENT.md`; it does not copy Kea code or add Kea as a dependency.

This directory is an implementation/qualification handoff, not permission to install or enable services on the build host. Production packaging, privileged installation, boot verification, upgrades and recovery tooling remain M11 gates. The old guided installer is explicitly historical and cannot silently install a competing Supervisor architecture.

## Ownership

```mermaid
flowchart TD
  rc[Administrator: rc.subr / service / sysrc] --> ctl[azuractl: short-lived, application UID]
  api[Authenticated application API: existing station/global permissions] --> typed[Typed station adapters and shared Runtime]
  ctl --> typed
  typed --> ownership[One ProcessManager registry, local private state]
  cron[OS cron: one minute scheduler] --> job[azuractl schedule]
  job --> ownership
  ownership --> native[Base FreeBSD daemon: locked PID files, finite recovery]
  native --> php[Application-owned FPM / Nginx / workers]
  native --> front[Per-station Icecast]
  native --> engine[Per-station accepted Rust engine]
  engine --> enc[Engine-owned FFmpeg / HLS subprocesses]
  os[OS administrator] --> deps[PostgreSQL / Valkey / cron]
```

PHP does not run service, sysrc, su, sudo or doas. There is no root broker, new control socket or resident azuractl server. The rc.d definition drops identity before reading application configuration. The tiny non-setuid C helper closes inherited descriptors and execs only `/usr/sbin/daemon`; it is not a supervisor. Root and set-id execution are rejected by the controller/helper.

## Configuration

Use the existing application `azuracast.env` mechanism. It is parsed by PHP as data, never sourced as shell code by a privileged wrapper. Its configuration and executable paths are administrative settings, not lifecycle HTTP request parameters.

| Setting | Purpose |
|---|---|
| `SERVICE_LIFECYCLE_DRIVER=native` | Default and sole production control profile. `supervisor-comparison` is explicit, non-production historical reproduction only. |
| `SERVICE_STATE_DIR` | Persistent private local directory, default a `service-state` sibling of the application checkout. Application UID owns it, mode 0700. Keep it outside station media, remote mounts and generic temporary cleanup. |
| `PHP_CLI_BINARY` | Actual CLI interpreter/wrapper, default `/usr/local/bin/php`. Shared workers and synchronization children use it consistently. |
| `NATIVE_DAEMON_LAUNCHER` | Installed non-setuid exec boundary, default `/usr/local/libexec/azuracast/daemon-launch`. |
| `NATIVE_READINESS_URL` | Literal loopback URL served by the owned Nginx, defaulting to `INTERNAL_API_URL`. Listener ownership and actual application JSON are checked. |
| `NATIVE_NGINX_BINARY`, `NATIVE_NGINX_PREFIX`, `NATIVE_NGINX_CONFIG` | Native foreground web server and its configuration. |
| `NATIVE_FPM_BINARY`, `NATIVE_FPM_CONFIG` | Native foreground FPM runtime and pool configuration. Standard `PHPRC`/`PHP_INI_SCAN_DIR` remain available to private profiles. |
| `NATIVE_CENTRIFUGO_BINARY`, `NATIVE_CENTRIFUGO_CONFIG`, `NATIVE_CENTRIFUGO_ENABLED` | Existing live-update component, enabled by default; explicit private profiles may disable it. |
| `NATIVE_SFTPGO_BINARY`, `NATIVE_SFTPGO_CONFIG_DIR`, `NATIVE_SFTPGO_ENABLED` | Existing SFTP component, enabled by default; explicit private profiles may disable it. |
| `ENGINE_BINARY`, `ICECAST_BINARY` | Existing typed station executable settings; not supplied by the station-control API. |

Nginx/FPM are foreground, application-UID processes. Bind unprivileged ports unless an administrator separately provides an approved privilege-separated front end or OS configuration. A root-owned external Nginx/FPM is not silently controlled by the web application. Do not retain simultaneous standalone rc.d owners for these same application-owned instances. PostgreSQL/Valkey keep their independent OS services.

The provided rc.d definition uses `azuracast_enable`, `azuracast_path`, `azuracast_php` and `azuracast_service_account`. Enable/disable uses normal administrator sysrc operations during an authorized installation. No root-owned application configuration is evaluated before dropping identity. The `su` path remains an administrator-installation qualification item; direct unprivileged status and private-file sysrc operations are separately testable without granting privileges.

## Administrative operations

Run as the configured application service identity, using the configured PHP CLI interpreter where needed:

```text
azuractl start
azuractl stop
azuractl restart
azuractl status --json
azuractl status --readiness --json
azuractl start -s php-worker,php-nowplaying
azuractl restart -s nginx
azuractl reload -s nginx
azuractl stop --station 12 --role backend
azuractl start --station 12 --role backend
azuractl status --station 12 --role all --json
azuractl schedule --json
azuractl version
```

The installation exposes the executable name through a symlink to the application entry point or a configured-interpreter wrapper; copying the PHP script away from its application tree would break its relative bootstrap. Bare status exits 0 for live managed processes, 1 for degraded control state and 3 when stopped; rc.subr maps a nonzero custom status to failure. Add `--readiness` for bounded authenticated dependency and owned HTTP checks; this still does not prove decoded audio. Source qualification invokes `PHP_CLI_BINARY backend/bin/azuractl`. Shared names are allowlisted. Station selectors are positive identifiers plus backend/frontend/all. No arbitrary executable, pass-through server arguments, PID, shell command, signal, alternate user or remote control target is accepted from HTTP. CLI access as the service UID is already an administrative capability; it does not bypass HTTP middleware.

Only Nginx provides safe reload here, after its real parser accepts the complete configuration. Station `reload` in the administrative utility is explicitly unsupported; use restart. The application preserves the established Icecast restart semantics. Backend candidates use the actual Rust validator. Icecast has a structural XML/port preflight, not a claim of a complete standalone Icecast schema validator. Runtime failures such as port conflicts remain explicit degraded/capped states.

Remote Icecast remains a broadcasting/polling target. Its old cross-jail Supervisor administration is historical comparison only. Native control must never substitute a local Icecast for an externally configured frontend; unsupported external administration is explicit. No replacement SSH service or remote root agent has been invented.

## Ordering, readiness and recovery

Startup performs bounded authenticated PostgreSQL/current-schema and Valkey probes, validates shared configuration, then starts FPM, Nginx and verifies actual application HTTP. It starts the existing finite-cycle queue/now-playing workers and enabled shared components, then local station frontends/engines. One station's activation failure is reported without stopping independent stations. Startup rollback targets only generations started by that invocation; a concurrent replacement is never blindly stopped. Boot performs no migrations, schema rewrites, ACME issuance or installation work.

Shutdown first fences new launches. It stops station engines while callback HTTP remains available, then frontends, workers/scheduled work and finally Nginx/FPM. Stop/status need no database or cache. An application shutdown preserves resume intent; an intentional station stop clears it. Administrative application startup does not resurrect deliberately stopped stations. Existing cron calls the same utility so finite scheduler tasks are registered, quiesced and cleaned through the same ownership model, rather than escaping application shutdown.

A native parent, child PID, held PID-file lock and verified identity are separate observations. PID files alone are insufficient. Environment launch markers are checked privately; where the native daemon environment vector is absent, exact launch-bearing title plus actual base executable and immutable identity corroborate the parent. Known native-parent and observed direct-child sessions anchor descendants when environment vectors are missing. Foreground FPM creates its own session; this is observed and persisted, including its pool workers. Unknown observations are not proof of death. Orphans and surviving stopping generations fence replacement. A lost parent does not skip graceful TERM to its verified child.

Default native automatic recovery is three retries at two-second spacing, followed by an observable cap. Manual authorized restart creates a new generation only after the previous generation is gone. Restart stop/start is serialized as one component operation, with candidate executable/configuration validation before stopping the old process. Successful finite PHP worker recycling does not consume crash retries; unsuccessful cycles are handled by daemon's finite policy. The existing five-message worker failure limit returns failure rather than a normal rotation; its threshold is unchanged. The scheduler has no automatic retry loop. Existing task children retain their owners, deadlines and locks; timeout checks and bounded polling are required.

Status distinguishes process admission/aliveness, intentional stop, retry wait, owner loss, unknown observation and cap reached. None alone proves healthy audio. Existing authenticated engine readiness, authoritative M7/M8 playback/feedback state, public now-playing publication and actual decoded listeners are separate layers. A start acknowledgement is not proof of audible broadcasting.

## Security, logging and blocked storage

State is private to the application account. HTTP diagnostics never return command arguments, process environments or raw launch tokens. Generated native adapter configurations and daemon output use mode 0600; state directories are 0700. Existing station log access keeps authorization and credential filtering. Shared diagnostics identify dependency failures without exposing connection exceptions/passwords.

Native failure retries are finite, avoiding an unbounded error respawn stream. M11 must install a reviewed newsyslog/retention policy for continuous service and engine logs, owned by the application account, with bounded size/count and correct handle-reopen behavior. Do not signal an unverified PID from a rotation template. `daemon -H` supports parent log reopen; Nginx uses verified USR1. Do not send unsupported HUP to the Rust engine or treat log rotation as an audio restart. Qualification installs no periodic rotation or system cron configuration. Full continuous-log packaging remains an explicit M11 obligation.

A hard-mounted NFS kernel task can remain blocked despite TERM/KILL. This controller does not promise to interrupt every kernel operation. Private local ownership state must remain accessible independently of station storage. A surviving generation remains stop-pending/degraded and fences replacement; administrator storage/OS recovery may be necessary. M9 administrative NFS detach/attach evidence is preserved, not reclassified as physical outage or stalled-I/O qualification. No NAS service interruption is part of M10.

## M11 packaging contract

- Build and install the non-setuid descriptor boundary with native compiler hardening appropriate to the release. Preserve qualified source/compiler/binary hashes.
- Install the reviewed rc.d/azuractl entry points and trusted configuration; create private persistent state/log directories before enabling the service.
- Supply actual application-UID Nginx/FPM configuration, listeners, required include files, PHP extensions and enabled optional-component configuration. Do not reuse the historical root/Supervisor recipe.
- Preserve separate OS dependency ownership and authenticated readiness. Resolve administrator-owned front-end integration explicitly.
- Install exactly one minute scheduler, using `azuractl schedule`; never enable duplicate task schedulers or recursive generic cleanup over feedback/service state.
- Install and qualify log retention/reopening, operational limits, upgrade/rollback and backup/recovery. Root branch and actual boot/jail startup require a separately authorized installation environment.
- Package the accepted patched Icecast or a subsequently verified upstream correction; do not silently replace it with an unqualified system binary.
- Preserve M1–M9 immutable evidence, corrected native dependency profiles, M7 emitted-frame timing, M8 feedback contracts and M9 catalogue/mount/atomic-transfer protection.
- Native live recording, bounded decoded preparation, real hard-NFS/UFS/provider resilience, long-form mixed-codec/resource qualification and the frozen release candidate's seven-day soak remain subsequent authorized work.

## Qualification boundaries retained for review

The native broadcasting profile exercises the actual PostgreSQL, Valkey, FPM, Nginx, queue worker, now-playing manager, periodic scheduler, two engines, Icecast instances and encoders. SFTPGo is mandatory production capability with administrator-controlled listener enablement; its M10 definition was disabled and unqualified in that profile. M11 must package and fully qualify application-managed SFTP before release-candidate acceptance. Centrifugo is retained for required real-time parity and also remains subject to native feature qualification. This is not a claim that they were exercised. Packaging must assess their actual native dependency versions/security disposition rather than blindly executing old source-build scripts.

Station isolation here is application authorization and independent lifecycle ownership. A shared application Unix UID is not a kernel sandbox against a compromised PHP process or encoder with that UID. Privileged OS administration, actual boot and unrestricted hard-NFS kernel stalls are not qualified by the unprivileged tests.

M11 separates installed configuration and persistent data from package-owned source. See `INSTALLED-CONFIGURATION.md` for the bootstrap/path, failure and lifecycle-ownership contract; installed package/boot qualification remains a distinct gate.

## SFTP idle timeout

Open **System Administration → System Settings → Services → SFTP → Idle Timeout (minutes)**.
One SFTPGo serves every station. The default is **15**. Enter a whole number such as
**60** for a longer session, or **0** to disable idle disconnections. Each SSH
connection has its own activity timer. A file browser can expire while another
connection is uploading.

**Save Changes** stores the selection without interrupting clients. After transfers
finish, use **System Administration → Server Status → Services → sftpgo → Restart**.
Only administrators with service restart permission can perform that action.
Restarting SFTPGo disconnects its clients. Stations can stay on air.

For a new package installation, the native bootstrap accepts
`AZURACAST_SFTP_IDLE_TIMEOUT` as an environment input. It seeds
`common.idle_timeout` in the generated `sftpgo.json`. Existing installations keep
their configured JSON value until edited. The admin setting takes precedence
via `env.d/azuracast-idle.env` under the SFTPGo configuration directory.
The application writes only `SFTPGO_COMMON__IDLE_TIMEOUT` there and leaves
host keys, hooks, storage locations and the other service options intact.
Keep this file with the service configuration when restoring backups.
Avoid setting a competing override for this key in another environment file.

The general settings API exposes `sftp_idle_timeout` when native SFTPGo is configured.
Use a JSON integer with `PUT /api/admin/settings/general`. Omitting the field
preserves the current value. The response to `GET` shows the saved value for
the next start. No application database schema update is required.
