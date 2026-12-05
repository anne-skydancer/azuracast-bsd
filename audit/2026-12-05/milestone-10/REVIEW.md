# M10 review — native service management

**Status: ready for review within the focused unprivileged native scope below. Stop at this gate. No M11, Lua, production deployment or Git push has been started.**

## Qualified revisions and preservation

Final exact-source native qualification: `c93b363e819e7abb90f0af102906eb73bdbb1d8a`. Before/after SHA-256 manifests confirm source bytes did not change during that run. The principal application integration is `5276eb8838eb0039a57f49c75fdb04136cdcf11e`, followed by explicit dependency-metadata preservation, qualification-fixture corrections and timing instrumentation. Core foundation `397714490` and Kea study `d47840664` remain preserved. The evidence revision is the Git commit containing this review; synchronization receipts identify the subsequent mirrored revision precisely.

Accepted M1–M9 source assertions/evidence and the M9 engine are preserved. The receiving base is `38cd7f1fc66a432bba382c69aade89dc1cb9b9b3`; accepted M9 product `a7f5b2e9b43168366b16a82ddabc807d9392c53f` remains in history. Protected tree comparison is empty. Composer Supervisor/XML-RPC packages changed classification to require-dev; all accepted package versions, source and dist identities are identical. The preexisting native `tests/Broadcast/.gitignore` line-ending difference remains unstaged and is excluded from synchronization.

## Implemented result

The native production path no longer requires Supervisor or its XML-RPC transport. A short-lived `backend/bin/azuractl` command, rc.subr entry point and authenticated application controls use the same typed lifecycle implementation and private local ownership registry. Base FreeBSD daemon provides finite automatic recovery. No new central control daemon, socket server, root broker, general Supervisor replacement or audio-engine redesign was introduced.

The actual pinned Kea source/configuration/PID utility/tests, license and FreeBSD ports rc wrapper were studied. The nonresident utility, validated service selection and rc delegation patterns were adapted. Static DHCP branches, executable passthrough, shell-sourced application configuration, PID-file-only identity, immediate background-start success and indiscriminate HUP were unsuitable unchanged. Dynamic station selection, authenticated control, owned readiness, bounded recovery and descendant fencing are the justified extensions. No ISC source was copied. See [Kea assessment](KEA-PRECEDENT.md).

Implementation covers ordered authenticated dependency readiness; FPM/Nginx and worker/scheduler ownership; station start/stop/restart; first administrative activation; retired-role and station deletion cleanup; invalid-candidate preservation; bounded crash recovery; process/session identity and PID-file distrust; stop without database/cache; desired/resume intent; and generation-checked rollback. The tiny non-setuid C helper closes inherited descriptors before fixed native daemon exec.

Architecture, process/dependency diagram, operations, configuration, permissions and M11 handoff are in `freebsd/native-services/README.md`. [Retirement matrix](SUPERVISOR-RETIREMENT.md) dispositions every active/historical category. [Defects and corrections](DEFECTS-AND-CORRECTIONS.md) separates demonstrated application repairs, intermediate controller defects and fixture errors.

## Qualification results

| Control | Observed result |
|---|---|
| Final exact-source native application | **57/57 passed**, no substituted callback/lifecycle responses |
| Two independent stations | Both decoded MP3, Ogg Vorbis, AAC and AAC HLS through real PHP/PostgreSQL/workers/Rust/Icecast/FFmpeg |
| Dynamic station | First CLI activation persisted metadata, produced its own decoded audio and active proxy; actual admin deletion stopped both roles and removed proxy while A/B continued |
| Ownership and authorization | Repeated/concurrent starts idempotent; invalid/foreign/view-only/shared-service operations denied without unauthorized generation mutations; body executable/PID/station fields cannot redirect control |
| Configuration safety | Invalid backend/frontend preserved working hashes/generations; retired role stopped its engine; real occupied HTTP port rejected auxiliary startup and rolled back only new owners |
| Crash recovery | Replacement engine admission observed **2.36 s** after deliberate KILL; expected-frequency decoded data across outputs observed by **5.06 s**; station B decoded independently |
| Dependency failure | Private PostgreSQL and Valkey interrupted; authentication probes failed; native stop still completed, repeat stop safe; authenticated restoration and app restart returned all codecs, retained history and replayed feedback |
| Startup / stop observations | First authenticated application/HTTP start **0.66 s**, post-dependency restoration start **0.75 s**. These are control/readiness durations, not first-audio times. Database/cache-unavailable stop **4.34 s**; later full stop **4.47 s**; repeat stop about **0.08 s** |
| Focused control groups | Identity, manager, edge/PID, admission, orphan grace, cleared-environment/session, task timeout/polling and worker-exit groups all exit 0; separate concurrent restart/stop and invalid-restart assertions pass |
| M4 independent control | **16/16 passed** on unchanged M9 engine, including native codec/output, metadata, failure isolation and encoder cleanup controls |
| Historical M5B/M5C controls | Complete actual application slices pass; M5C matrix **58 checks, 0 mismatches**, middleware/concurrent requests/DJ/configured shared storage and requested audible playback pass |
| Storage / feedback | Original storage **19 tests, 0 failures**; local atomic, staging, nested-mount protection, catalogue and actual PostgreSQL feedback protocol controls pass |
| PHP / frontend checks | PHP syntax, level-6 PHPStan and native Vue/TypeScript pass. PHPCS has zero errors and retained line-length warnings, documented in output |
| rc integration | Actual rc.subr unprivileged stopped status and private-file sysrc enable/disable pass. No system rc install, host enablement or privileged boot claim |
| Final shutdown | Registry stopped; independent metadata/launch-association audit found no surviving known native members, launch markers or Supervisor processes. Two unavailable environment vectors are explicitly reported |

Actual decoded PCM for nine listeners is preserved losslessly with raw SHA-256, arrival observations, decoder restarts and the station/media/playlist mapping. Callback/control events and persisted history evidence are sanitized and preserved. HLS arrival is not acoustic elapsed time; no acoustic continuity is claimed through deliberate engine termination or full shutdown. Recovery numbers are one focused observation, not a guaranteed service-level bound.

## Environment and deviations

FreeBSD 15.1-RELEASE-p7, existing UID anne 1001; private PHP 8.5.13, PostgreSQL 18.7, Valkey 9.1.3, Nginx 1.30.8, FFmpeg 9.0.2, corrected Python 3.12.16 and the accepted privately patched Icecast 2.5.0. The accepted engine SHA-256 remains `430ba07f1d568a1de04bd1001215330cc84ae03662623cccf5a4bffe7ea6863f`. Exact binaries/compiler/dependency commands and hashes are archived.

Relative to accepted qualification profiles: the Rust binary, native dependencies, storage and audio assertions are retained; M10 replaces temporary process control and adds a no-dev production vendor tree, private native FPM/Nginx configuration and native helper. Explicit historical comparisons retain Supervisor only in their disposable non-production profile and finish before final native qualification. Their environment, initial-HTTP and JSON-negotiation corrections do not alter original assertions or manufacture responses. Failed attempts are retained.

Four focused native snapshots each observed 31 managed processes. Aggregate RSS was 1,016,624–1,046,540 KiB and numeric descriptors 280–291; raw per-process CPU/RSS/descriptor data is archived. RSS sums include shared mappings repeatedly and exclude OS dependencies/harness listeners. These observations neither prove a leak nor establish a plateau, sustained capacity or production memory bound.

## Remaining limitations and review decisions

- M11 must package/install/qualify entry points, the non-setuid helper, trusted account/configuration and state directories; actual boot/jail startup and privileged identity drop; exactly one scheduler; log rotation/reopening and retention; operational limits; upgrades, rollback and recovery. No privileged branch or installed service was exercised here.
- Centrifugo and SFTPGo native definitions remain but were disabled in the isolated broadcasting profile. Their actual native binaries/configuration and feature-specific qualification are required before enabling those features in a release candidate. Do not equate Supervisor retirement with qualification of those optional features.
- Remote Icecast broadcast/poll support remains; cross-jail Supervisor administration is comparison-only. Native remote administrative control is explicitly unsupported, not silently redirected to a local process. Broader external compatibility remains to qualify.
- Shared application-UID isolation is not a kernel sandbox against compromised code with that UID. Process observations/signals use native identity corroboration, not an atomic pidfd primitive. Unknown observations or surviving old generations remain a fence/degraded condition.
- Hard-mounted NFS kernel I/O can survive userspace TERM/KILL deadlines. Local ownership state stays independent of media. Stop-pending prevents overlapping replacement; administrator storage/OS recovery may be necessary. M9 administrative NFS detach/attach evidence is carried forward, not repeated or promoted to physical outage/stalled-I/O qualification.
- Retain native live recording, bounded decoded PCM preparation/memory, actual UFS/remote-provider compatibility, representative long-form mixed-codec/resource qualification and the feature-complete frozen candidate's separate seven-day run as outstanding work. No endurance run was performed.
- Icecast preflight validates structure and ports, not a complete schema. Source/controller failure still reports degraded/capped state where a runtime condition cannot be preflighted. Recovery of a process is distinct from application correctness and actual decoded audio.

The evidence supports review of M10's native lifecycle and focused application/broadcasting scope. It does not establish production installation or final production readiness. FreeBSD remains authoritative; Windows receives only committed, previewed, hash-verified content. See `sync/verification.json` and `sync/README.md` for payload delivery and the subsequent receipt-only delivery procedure. The final receiving revision is the Git commit containing that receipt; the final session verification confirms it. Stop here pending user review.

## Deliverable map

1. Existing dependency audit: `PHASE-A-AUDIT.md` and preserved inventories.
2. Mechanism/design probes: `PHASE-B-DESIGN.md`, native man/capability/core evidence, Kea assessment/manifest/probes.
3. Current architecture/diagrams/security/operations: `freebsd/native-services/README.md`, retirement matrix.
4. Definitions/implementation: `freebsd/webapp/rc.d/azuracast`, `backend/bin/azuractl`, `backend/src/Service/Native`, existing typed adapters/UI.
5. Reproduction, native and accepted controls: `REPRODUCTION.md`, `tests/NativeLifecycle`, `tests/NativeServices`, `native-final`, `focused-final`, `accepted-regressions`.
6. Defects/repairs/limits/M11: this review, defects document and native README.
7. Preservation, versions/hashes/audio/sync: manifests and receipts in this directory.
