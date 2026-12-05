# M9 qualification status — network gate remains open

Qualified implementation committed on authoritative FreeBSD: `a7f5b2e9b43168366b16a82ddabc807d9392c53f`. Accepted M1–M8 baselines and immutable evidence remain unchanged. No production infrastructure, privilege changes, system packages, deployment or Git push occurred. M10 and Lua work have not started.

## Completed

- Actual nullfs rw/ro/nested visibility and mode probes, missing-mount startup/catalogue protection, active-broadcast interruption and complete same-process audible recovery. The focused complete cycle preserves original catalogue and playlist identifiers; station B remains independently audible. Station A's return to its own decoded music measured about 5.35 seconds after the runner observed restoration. HLS buffering is not acoustic elapsed time.
- Actual 16 MiB ZFS quota exhaustion: `errno=69 Disc quota exceeded`; original destination retained, partial staging removed and successful complete transfer after actual capacity reclamation (about 5.25 seconds in the recorded run). No host-wide fill or configuration change was performed.
- Actual PHP/PostgreSQL independent/shared catalogue checks, concurrent observations, administrative diagnostics, recording mover comparisons and current-schema upgrade.
- Final actual S3-compatible loopback protocol fixture → SDK → authenticated copy callbacks → bounded staging → Rust → four decoded MP3/HLS listeners → persisted M8 history. All 14 checks pass. Short transfer and service-unavailable faults recover; independent station audio and responsive control remain demonstrated.
- Rust unit suite: 140 passed, 2 explicitly ignored; deterministic offline audio: 13 cases; accepted M2 storage: 19 controls; focused staging, atomic copying, provider wrappers and nested-observation tests pass. Legacy PHP Unit: 7 tests/22 assertions. PHP syntax and frontend types pass. PHPCS has zero errors with line-length warnings; PHPStan retains only the two reproduced accepted bigint union findings.
- Relevant accepted controls pass: M4 16 broadcasting checks; M5B complete application slice; M5C sequential/shuffle/random with 58-check workflow matrix per run plus concurrent HTTP ownership/feedback controls; readiness 26; lifecycle/failure recovery 67; M8 protocol 26, recovery 29 and bounded outage 18; M7 normal/short timing 14 checks each. These include earlier-candidate evidence, explicitly distinguished from the two final exact-source storage controls in `implementation-binding.json`.
- Seventeen archived control runs and 46 losslessly compressed decoded listener files, including the initial partial mount run retained as investigation rather than a complete pass. Source/binary hashes, dependency versions, commands, observed defects/repairs and resource limits accompany the evidence.

## Remaining before the M9 review gate

The administrator has authorized disposable network storage but provisioning/readiness is pending. Actual network-mounted storage interruption/restoration qualification must be completed, or the user must explicitly defer it. Neither the nullfs mount nor the S3 protocol fixture substitutes for that check. The implementation is committed; M9 is not declared complete and no acceptance recommendation is issued while this gate remains open.

After network qualification: append its native evidence/disposition, close the review with exact implementation/evidence revisions, then preview and hash-verify the final receiving Windows mirror. Previewed intermediate synchronization may preserve the already qualified implementation/evidence without closing this gate.

## Missing functionality and later qualification

Native live recording production remains missing; existing recording storage/admin/movement functionality is distinct. A future writer needs complete-file publication, collision-resistant session/UTC naming, bounded producer spool and recovery/retention policy. Full-buffer media preparation still needs later resource qualification; compressed transfer limits do not bound decoded RAM. No audio pipeline redesign was introduced.

Actual UFS backing, external SFTP/Dropbox/S3 deployments, hard network/kernel stalls, nested topology races, arbitrary remote upload atomicity, ACL/power-loss semantics, unmanaged download-root cleanup, representative long-form mixed-codec workloads and sustained resource/capacity behaviour remain separately documented limits or later release qualification. No extended endurance was performed. The seven-day uninterrupted frozen-release qualification remains deferred to release-candidate maturity.

See `STORAGE-CONTRACT.md`, `UPSTREAM-PARITY.md`, `FINDINGS.md` and `REPRODUCE.md` for exact paths, contracts, distinctions and reproducible commands.
