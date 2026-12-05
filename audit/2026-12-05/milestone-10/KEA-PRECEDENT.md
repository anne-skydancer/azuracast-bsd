# ISC Kea precedent and M10 disposition

## Sources actually examined

The reproducible fetch manifest pins source bytes, SHA-256 and exact URLs in `kea-reference-manifest.json`. Private downloaded originals remain in the qualification cache; none is installed or executed against a real Kea service.

- ISC Kea master: `1165ddb789791731f9d372f4679730ed6fa04045`.
- ISC release `Kea-3.2.1`: `1737462bc79276e3269304ea8cd3d1c03400e30d` (the tag object itself differs from this commit).
- FreeBSD ports: `893a07cb5b8f7de2bf7661ae7ef6b49180305b44`, `net/kea/Makefile` and `net/kea/files/kea.in`. This revision packages 3.2.1, revision 1.

ISC files reviewed: `src/bin/keactrl/keactrl.in`, `src/bin/keactrl/keactrl.conf.in`, `src/bin/keactrl/tests/keactrl_tests.sh.in`, `src/lib/util/pid_file.cc`, `doc/sphinx/arm/keactrl.rst`, `COPYING`. Pinned URLs in the manifest are authoritative; cached web summaries of moving master differ from fetched bytes.

## What the actual implementation does

`keactrl.in` is a short-lived shell command dispatcher, not a resident supervisor. `get_pid_from_file` builds a path from the configuration basename and server executable name. `check_running` reads its PID and checks existence with ps. `start_server` skips a live PID or backgrounds the selected command. `stop_server` sends TERM; `reload_server` sends HUP. Neither waits for readiness or completed shutdown. The status branch prints activity and configuration locations.

The sourced shell configuration supplies executable/configuration paths and enable switches. `run_conditional` validates named selection; start respects enable flags, whereas the actual stop/reload branches bypass them. In the inspected source status reports the static server set even with selection. Current master adds server-option merging absent from 3.2.1. The source and manual are therefore distinguished rather than assuming release and development behavior match.

The upstream tests cover server selection, repeated starts, reload and disabled/selected stops; their external waits do not make those waits part of keactrl. The separate C++ PID utility includes a lock class, but the shell PID checks are not equivalent to lock-backed authenticated process identity.

## Native source-pattern probes

`reproduce/kea_probe.py` configures the exact pinned shell templates and runs them as anne against deliberately created disposable Python signal targets. It does not run DHCP, bind privileged ports or claim qualification of actual Kea servers. Both inspected versions demonstrated:

- Invalid service selectors fail; disabled start skips launch.
- A deliberately foreign live PID in the expected PID file is reported active and blocks start.
- Selected HUP/TERM reach that disposable target even with its enable flag disabled.
- Stop returns while the signal target remains alive for its deliberate one-second drain.
- Starting an absent executable returns zero while the background command reports failure.

These are adaptation constraints, not a claim that arbitrary system services were attacked. Every target was created and reaped by the probe. Exact outputs, durations and assertions are in `kea-pattern-results.json`.

## Reuse and adaptation decisions

| Kea mechanism | M10 disposition | Reason and retained contract |
|---|---|---|
| Nonresident named administrative utility | Adapt as azuractl | One command entry point; no new monitor, root broker or IPC daemon. |
| rc.subr wrapper delegates operations | Reuse pattern | Native rc.d invokes the same utility used interactively; service/sysrc provide boot administration. No separate process owner. |
| Configuration chooses enabled services and paths | Adapt | Keep one typed application/environment configuration and fixed shared-service definitions. Do not introduce a divergent station registry or source application configuration as shell code. |
| Validated service selection | Adapt | Allowlisted shared names plus validated station identifier/role; resolve station commands from trusted adapters. No arbitrary binary or passthrough arguments from HTTP. |
| Stop disabled services | Retain principle | Disabling a station must not make its existing owned process impossible to stop. Stop/status must work with PostgreSQL or Valkey unavailable. |
| PID file plus ps existence | Unsuitable unchanged | M10 explicitly requires PID-reuse/foreign-owner rejection. Keep the qualified same-UID launch identity, native locked owner PID file and descendant fencing. |
| Background launch and immediate success | Unsuitable unchanged | Track created/alive separately from authenticated control, dependency and HTTP readiness; decoded listeners establish audio. |
| TERM shutdown | Adapt | Retain graceful signal, then bounded observation and verified-owned escalation; never signal an arbitrary PID from a file. Persist intentional stop before signalling. |
| HUP for every reload | Unsuitable unchanged | Nginx permits validated reload; accepted Icecast requires restart and engine timing/feedback semantics remain unchanged. Reject unsupported safe reload rather than pretending. |
| Automatic recovery | Add only demonstrated requirement | keactrl provides none. Use existing base daemon(8) finite restart count/backoff, not a new supervisory loop. Preserve separate normal-success PHP worker recycling. |
| Static server set | Extend for stations | Existing station entities/adapters supply dynamic station definitions; both administrative and authenticated application paths use the same ProcessManager and state. |
| Active/inactive diagnostics | Extend | Report desired stop, retries, cap reached, unknown ownership, blocked shutdown, dependency failure and authenticated readiness separately. |
| Kea DHCP-specific process/configuration code | Do not copy | Replacing its static DHCP branches, PID assumptions and shell dispatch would discard most useful code and still need application adapters. |

## FreeBSD integration and privilege boundary

The inspected `net/kea/files/kea.in` loads rc.subr, declares enable/required-file settings and delegates start/stop/status/reload to keactrl. Its Makefile uses USE_RC_SUBR and conditionally includes database ordering. This supports a similarly small AzuraCast wrapper, not installation of Kea or another process manager. rc ordering alone does not establish authentication or application-schema readiness.

For M10, an administrator-installed rc.d definition will drop to the configured application identity before loading application-controlled configuration. No system files are installed during qualification. The PHP web process will not invoke service, sysrc, su, doas or sudo. The application and azuractl call the same typed lifecycle implementation; daemon(8) owns each launched process, and Rust remains the encoder/HLS owner. PostgreSQL, Valkey and cron retain OS ownership. The utility exits after its operation.

Administrative selectors do not bypass web authorization: CLI access as the service UID is an existing trusted administrative capability, while HTTP keeps station/global middleware. Root execution is rejected by the same-user controller. No setuid executable is introduced. Kea's executable selection, sourced shell configuration and printed command strings are not suitable as a delegated web API.

## Licensing disposition

ISC identifies keactrl and its PID utility as MPL-2.0; the project COPYING supplies its terms. MPL permits reuse/modification subject to its notices and source obligations for covered files. AzuraCast declares AGPL-3.0-or-later. Direct copying would require retaining applicable notices and reviewing covered-file/larger-work distribution obligations, including secondary-license conditions. The selected implementation copies no ISC source: it adapts the administrative pattern using existing AzuraCast PHP classes and native FreeBSD facilities. This avoids adding Kea or a derivative keactrl as a dependency. If later code is copied, record exact provenance and license disposition before distribution.

## Reconciliation with work already completed

Preserve commit 397714490 and its controller tests. They demonstrate M10 requirements absent from keactrl: finite recovery, ownership validation, descriptor isolation, concurrency control and orphan fencing. They are not a competing administrative architecture. Rename the uncommitted `native-services` administrative prototype to azuractl, add named/station selection, and have rc.d and the application use the same implementation. No resident azuractl process is warranted.

Remaining integration is not yet qualified. Finish the administrative interface, shared application startup/shutdown serialization, readiness and configuration activation, then qualify the actual no-Supervisor two-station stack. Preserve all original assertions and the accepted audio/storage baselines. This assessment does not declare M10 complete, Supervisor retired or the system production-ready.
