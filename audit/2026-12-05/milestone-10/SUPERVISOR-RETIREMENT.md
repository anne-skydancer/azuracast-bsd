# M10 Supervisor retirement and security disposition

The Phase A inventories are preserved. Native production uses `SERVICE_LIFECYCLE_DRIVER=native`, default, and one shared typed controller. The explicit `supervisor-comparison` profile is rejected in production. No Supervisor or XML-RPC package is installed in the qualified no-dev production vendor tree.

| Component | Authoritative lifecycle owner | Native disposition | Privileges / recovery | Qualification |
|---|---|---|---|---|
| OS PostgreSQL, Valkey | Administrator / their existing OS services | Read-only authenticated dependency diagnostics; PHP cannot restart them | Existing OS accounts; application credentials only | Real private interruption, authenticated restoration, application stop with both unavailable |
| Application startup/shutdown | rc.subr delegates to short-lived azuractl | Same typed classes and private registry as application controls | Drop to application UID; no root broker | Direct unprivileged rc status and private sysrc file; actual boot/root branch deferred |
| PHP-FPM, Nginx | Native daemon generation registered by Runtime | Foreground application-owned instances | Finite crash cap; parser preflight; Nginx HUP/USR1 only | Real application, owned listeners, invalid configuration, occupied port, rollback, cleanup |
| Station Rust engine / local Icecast | One private native generation per station role | Typed adapter arguments; no Supervisor generation/RPC in native path | Same application UID, bounded recovery and verified graceful/forced signals | Actual authenticated actions and decoded two-station outputs |
| FFmpeg / HLS | Existing Rust engine | Ownership unchanged; tracked descendants included in native cleanup fence | Existing engine child deadlines and cleanup | All accepted codecs, station crash/restart, final residue audit, M4 control |
| Queue / now-playing workers | Native daemon plus narrow normal-success cycle launcher | Successful finite rotation is distinct from failure; no competing crash loop | Three retries, two-second delay; actionable cap | Real workers, PostgreSQL now-playing query; separate actual Symfony failure-exit control |
| Periodic scheduler | Exactly one OS cron entry calling azuractl schedule | Finite task registered in same registry; shutdown admission fence | No automatic retry of periodic job | Actual successful persisted scheduler timestamp and exit |
| Maintenance/synchronization children | Existing PHP parent runners | Retain task locks; enforce existing child timeout; bounded polling | Same UID; no separate rc service for every child | Targeted timeout and CPU observation controls |
| Centrifugo, SFTPGo | Typed Runtime definitions when enabled | Retained native foreground definitions; not qualified by disabling Supervisor alone | No replacement architecture | Disabled in isolated broadcast profile; binary/config/feature qualification required before release enablement |
| Remote Icecast | External administrator | Broadcast/poll connectivity retained; historical Supervisor administration comparison-only | No SSH/root agent or silent local substitution | Explicit unsupported native administrative operations; broader external compatibility carried forward |
| HTTP admin/station controls | Existing permissions/middleware then typed lifecycle service | Allowlisted shared names and station/role identifiers; request bodies cannot supply executable/PID/signal | No unrestricted OS service access; FPM self-restart rejected over HTTP | Valid operations and denied cross-station/view-only/operator/invalid bearer operations, no generation mutation |
| Installer / old watchdog / Supervisor scripts | Historical development only | Explicit legacy opt-in gate before mutation; M11 must provide native installation | No installation performed | Syntax/help/static guards, not production installation qualification |
| Composer Supervisor / XML-RPC | Development comparison only | Moved to require-dev; all accepted versions/source/dist metadata preserved | No native runtime dependency | Production vendor exclusion and real no-Supervisor run |
| Accepted tests and evidence | Immutable baseline | Historical references preserved, explicit new comparison launcher | No assertion changes | Preservation manifest; comparisons distinguished from final native qualification |

## Security boundaries

The administrator chooses trusted executable/configuration paths. HTTP selects only validated service/station identifiers under existing authorization middleware. Structured argv is constructed by server-side adapters. Lifecycle status excludes argv, environments, raw generation secrets, connection passwords and private keys. Private local state directories are mode 0700; generated state/config/output files are mode 0600. A symlink/foreign-owned runtime directory is rejected. PID files alone do not authorize a signal. Native kernel identity, launch association and verified process/session ancestry are corroborated. Unknown observations and surviving old generations fence replacement.

All instances in this profile share an unprivileged application UID. This is application authorization and lifecycle isolation, not a kernel sandbox against arbitrary code execution with that UID. There is no new privilege boundary promising protection against a compromised same-UID encoder/PHP process. No sudo/doas/root control permission is granted to PHP.

Shutdown/status do not construct the application or require database/cache availability. Intentional station stop clears resume intent; application shutdown preserves prior intent. Restart is serialized through stop/start and validates its executable before disrupting a functioning generation. A late rollback is generation-checked. Parent loss still permits verified graceful child termination. Blocked hard-NFS kernel I/O can survive userspace deadlines; report stop-pending and fence replacement rather than claiming success.

## Required subsequent work

M11: native build/install of the non-setuid exec boundary and entry points; private persistent directories; production FPM/Nginx/optional-service configuration; exactly one scheduler; reviewed newsyslog retention/reopen policy; separately authorized boot/jail startup and identity-drop qualification; upgrade/rollback/recovery; accepted patched Icecast packaging and dependency security review.

Carry forward accepted M9 native recording, bounded PCM preparation, hard-NFS stalls/physical outages, actual UFS/providers, long-form mixed-codec/resource qualification. No extended endurance run, production deployment, Lua or M11 implementation is part of M10.
