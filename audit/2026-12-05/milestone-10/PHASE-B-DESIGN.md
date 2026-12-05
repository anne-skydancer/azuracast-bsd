# M10 Phase B — selected native mechanisms and implementation boundaries

This design follows Phase A and native probes. It is not a completion claim. Product implementation proceeds in small qualified changes.

## Mechanisms selected from actual native evidence

Use base FreeBSD rc.subr/service entry points for administrator startup and native daemon(8) for owned foreground processes. The installed daemon supports locked parent/child pidfiles, duplicate rejection and a finite restart count. `-C 2` permits three total launches and then exits, for both failed and successful child exits. This latter result matters: applying the cap directly to the existing periodically exiting PHP workers would eventually stop healthy background processing.

No new central control daemon, socket server, general-purpose supervisor or root broker is justified. The PHP application can operate its same-UID local stations using structured base-command arguments. Base `ps --libxo json` and `procstat --libxo json` expose process ownership, parent/group/session identity, executable and a per-launch environment marker to the unprivileged account. The installed private PHP lacks POSIX/PCNTL; no additional PHP extensions are required merely for these controls. Native process inspection must capability-fail safely if unavailable. Environment data is inspected internally and never logged or returned.

A small nonresident launch guard may be required to check persistent desired state and orphaned owned descendants before each native daemon respawn, then use native shell `exec` to replace itself with the registered foreground process. This does not add a resident station control process. Only known registered application service identifiers are exposed to application/console operations; commands are constructed by typed server-side adapters, not request payloads.

For finite normal worker rotation, preserve existing PHP worker commands and child ownership. A narrow launcher may repeat only successful normal cycles and propagate failure to native daemon's capped recovery. Its necessity is demonstrated by the normal-exit cap probe. It is not a competing crash-restart mechanism. Exact implementation and signal/child semantics still require focused native tests before selection is considered qualified.

## Ownership and security contracts

The OS administrator owns dependency daemons and privileged service operations. The application UID owns native station engines/frontends and its background tasks. Rust retains encoder/HLS ownership. The existing now-playing/task runners retain their own bounded subprocess sets; not every PHP child becomes an rc service.

Every lifecycle operation is serialized per registered component. Persistent desired stop must be recorded before signalling; intentional stop must not trigger daemon resurrection. PID files alone never identify a process: ownership, launch marker, held native PID-file locks and corroborated process/session information are checked. Stale/foreign identifiers must never cause an unrelated signal. Unknown observation is not proof of death. Orphans or a still-live stopping generation fence replacement, preventing duplicate engines even after controller failure.

Graceful stop signals the verified native parent, allowing the existing engine to flush and close children. Any forced escalation is bounded and confined to verified owned descendants/session members. A blocked hard-NFS kernel task may survive TERM/KILL; the result remains stop-pending/degraded and replacement remains fenced. M9 administrative detach/attach evidence is carried forward, not misrepresented as physical outage qualification.

Application station commands use structured argv from existing typed adapters. Shared-service names are allowlisted. No arbitrary executable, signal, command string, runtime directory or remote target comes from a lifecycle API payload. Station middleware/ownership checks remain authoritative. Native state is private to the configured application UID and kept outside media libraries; generic temporary cleanup must not remove service ownership or durable feedback state.

## Integration decisions being resolved during implementation

- Preserve remote Icecast broadcast connectivity while retiring its Supervisor transport from the native production path. Do not silently control a local process for a remote frontend. Optional legacy comparison may retain the old transport without making it a production requirement. Any unsupported remote administrative action must be explicit, not disguised as success.
- Nginx/PHP-FPM privileged OS instances are not controllable by granting root to PHP. Private/application-owned native instances can use bounded same-UID control; privileged OS administration remains explicit. Configuration activation and UI restart capabilities must reflect actual ownership.
- Use one scheduler owner. Existing cron and task-lock mechanisms are candidates; do not install host crontabs or introduce competing schedulers without the private qualification demonstrating the selected path.
- Separate normal successful worker recycling from crash budgets, and reproduce suspected task-runner timeout/busy-poll defects before repair.

Native definitions, dependency/authentication readiness, meaningful status, application integration and final no-Supervisor two-station qualification remain required. No system service installation, host configuration modification, NAS outage, M11 packaging, Lua or push is authorized.

## Demonstrated descriptor boundary correction

The first same-UID controller prototype passed start/launch but repeated start blocked on its action lock. The descriptor was inherited into the daemon child. Native daemon's `-f` closes standard descriptors, not every open PHP request/log/lock handle. Therefore a tiny unprivileged C exec boundary calls native `closefrom(3)` before replacing itself with the fixed `/usr/sbin/daemon`. It accepts no alternative program, refuses root/set-id use, exposes no network endpoint and leaves no resident process. Own PHP lifecycle files also use close-on-exec modes. This is a demonstrated process-isolation requirement, not a new supervisor architecture. Qualification must verify unrelated sentinel descriptors and repeated/concurrent lifecycle actions, not merely a successful launch.


## Final implementation disposition

The prospective decisions above are retained as the original design record. Their implemented disposition is documented in `freebsd/native-services/README.md`, with the Kea amendment assessment in `KEA-PRECEDENT.md`.

The selected implementation is a nonresident azuractl entry point and shared typed PHP controller, base daemon finite recovery, local private ownership state, a non-setuid closefrom/exec boundary and exactly one OS-cron scheduler entry. No new control server is introduced. Session observations include FPM's independently created session and pool children. Native parent identity can be corroborated by its exact launch-bearing title when procstat omits its environment vector. Unknown ownership remains a replacement fence.

The implementation validates candidate configurations before disrupting healthy generations, serializes restart, stops retired station roles, initializes first administrative station activation, and reloads generated proxy routes after native station deletion. Supervisor/XML-RPC packages remain development-only for immutable historical comparison. Native production qualification uses a no-dev vendor tree without either package.
