# M9 review gate

Recommend accepting M9 within its documented native storage implementation and focused qualification scope. Actual NFS administrative recovery qualification is complete. Stop here for review; M10, Lua, production deployment and Git push remain unauthorized.

## Revisions and preservation

- Product implementation: `a7f5b2e9b43168366b16a82ddabc807d9392c53f`.
- Initial storage evidence: `12fe4685e04bc57b99dc5da41dfc81bc00543737`; initial synchronization receipt: `36bae711f5c41cc5558a397b4719b20c7b156ac2`.
- Qualified NFS harness: `b892a55de5db90bbcfc5c3cf8feb45347731e017`. The evidence revision is the Git commit containing this review. A subsequent synchronization receipt identifies the exact reviewed receiving revision.
- Native M9 engine SHA-256: `430ba07f1d568a1de04bd1001215330cc84ae03662623cccf5a4bffe7ea6863f`. Backend, engine and frontend product sources remain byte-for-byte unchanged from the qualified implementation during the NFS extension. Accepted binaries, dependency lockfiles, original M1–M8 assertions and audit evidence were reverified unchanged.
- FreeBSD remains authoritative. Windows receives only previewed committed changes and is verified by SHA-256. The pre-existing native CRLF-only `tests/Broadcast/.gitignore` change remains excluded.

## Qualified results

Existing native regression evidence remains valid: Rust 140 active unit tests (2 ignored), 13 offline audio cases, 19 original storage controls, legacy PHP Unit 7 tests/22 assertions, M4 16 broadcasting checks, M5B complete application slice, all three M5C playlist orders and ownership/request controls, readiness 26, lifecycle 67, M8 protocol 26/recovery 29/outage 18 and two M7 timing controls with 14 checks each. Final exact-source catalogue and S3-compatible protocol broadcasting runs accompany earlier-candidate evidence; differences are retained rather than concealed. The NFS driver extension's default catalogue/SDK/recordings administration case was also rerun successfully.

Actual nullfs rw/ro/nested mount interruption and complete recovery, catalogue/shared membership preservation and independent station audio are documented. Actual 16 MiB ZFS exhaustion reports `errno=69 Disc quota exceeded`, retains the valid destination, removes partials and recovers after measured capacity reclamation. Neither is substituted for NFS qualification.

Vault's separate physical QNAP export was recognized as actual NFS; administrator `nfsstat -m` confirms NFSv4.1/TCP, hard, sec=sys, 65536-byte read/write buffers and close-to-open consistency. The six successful preflight results include real NFS process-interrupted copying and complete retry. The continued application run passes all 18 recovery checks: unavailable-mount startup, actual callback rejection, guarded write denial, catalogue/playlist identity preservation, independent station B decoded MP3/HLS audio, active administrative unmount and restoration, fresh NFS callbacks and station A decoded recovery, unique M8 occurrences and four retained decoded captures. Actual PostgreSQL history ownership and exact completed eight-second frame counts are separately verified.

No valid destination was replaced by partial NFS data. Terminating only the disposable copying child after a real staged NFS write retained the original, released its lease, permitted orphan cleanup and allowed a complete atomic retry. This was process interruption on actual NFS, not a physical network fault. The administrator independently confirmed no generated library appeared in the unmounted underlay. No valuable parent media, other NAS directory, NAS permission configuration or global NFS service was accessed or changed.

## Recovery measurements

| Administrative restoration | First fresh successful copy completed | MP3 decoded station A observation | HLS decoded station A observation | Runner completed both observations |
| --- | ---: | ---: | ---: | ---: |
| After missing-mount startup | 23.39 s | 48.37 s | 44.90 s | 49.13 s |
| During active broadcasting | 15.83 s | 24.45 s | 32.64 s | 32.95 s |

Times are relative to the runner observing the mount restoration. They include preparation, fallback and transport/decoder buffers; they are not pure acoustic or kernel remount latency. Successful NFS copy callbacks took about 10–12 ms. Callback spacing and the configured 27.52-second `resources/error.mp3` are consistent with existing prepared-fallback cycles accounting for longer recovery; this is explicitly an inference, not proof of every internal scheduling delay or a universal recovery bound. No immediate recovery promise is made. HLS buffered duration is not treated as elapsed acoustic time.


Station B's decoded captures contain zero low-RMS silence (threshold 50 on s16 samples in 100 ms windows) and no decoder exit between startup readiness and completion of the final recovery observation. Cold-start HLS retries and MP3 decoder exits after intentional shutdown are retained outside that window. Station A's fallback periods include up to 5.3 decoded seconds below that threshold; the configured fallback itself contains about 5.1 seconds of low-amplitude audio. Continuous own-library music while storage is absent is not claimed. See `nfs/recovery/decoded-continuity.json` and `fallback-silence-reference.json` for the measurements and scope.

## Demonstrated repairs and qualification corrections

The product repairs in the existing implementation remain: declared mount protection, incomplete/concurrent catalogue retention, immutable bounded complete staging, active-lease-safe cleanup, nested orphan discovery, atomic local publication, provider streaming/S3 validation and recording mover collision/capacity preservation. No additional product defect was demonstrated by the NFS extension; no engine redesign or dependency changes were needed.

Two qualification corrections are retained transparently. An initial probe assumed readable underlay access and raised `PermissionError`; its preflight results remain valid, but that attempt is not reported as a complete broadcast pass. A new private application run resumed the seeded NAS files, verified identical expected audio hashes, and qualified identity preservation within its own database. Actual guarded write rejection and the administrator's absence check replaced the invalid inspection assumption. Separately, an unsupported `nfsv4acls` input option was removed from an advisory restoration command after `mount_nfs` rejected it. The successful command preserved the actual negotiated configuration; NFSv4-style ACL readback succeeded. Original executed source and the one-line advisory correction are archived; assertions were not weakened.

PHP syntax, Python compilation and the default driver control pass. Existing static results remain: frontend types pass, PHPCS has zero errors with line-length warnings, and PHPStan retains only the two reproduced accepted bigint union findings. Full dependency/profile details, commands, source/binary hashes, raw decoded artifact hashes and redacted callback/database evidence are linked from `REPRODUCE.md` and `nfs/REPRODUCE.md`.

## Remaining functionality and qualification limits

- Native live recording production remains missing. Storage configuration/admin/movement is implemented; a future writer needs complete-file publication, collision-resistant session/UTC naming, bounded producer spool and recovery/retention policy.
- Full-buffer preparation remains a resource concern. Transfer file-size bounds do not bound decoded RAM. No representative long-form mixed-codec or sustained capacity/stability claim is made.
- Administrative detach/attach does not qualify NAS outage, packet loss, disconnected networks or stalled hard-mounted kernel I/O. Hard NFS can block beyond application timeouts. This remains a production qualification and operational design gate.
- Actual UFS backing and external SFTP/Dropbox/S3 deployments remain separate qualification. The controlled S3 protocol fixture and actual SFTP wrapper/Dropbox construction tests are labelled accurately.
- Filesystem/DB observations are not one atomic snapshot. Undeclared topology, forced/concurrent mount changes, same-size/same-mtime rewrites, remote upload atomicity, unmanaged download-root cleanup, extended ACL/power-loss semantics and broad production capacity remain documented limits.
- The seven-day uninterrupted frozen-release qualification and staged extended endurance remain deferred to release-candidate maturity.

All test application services have stopped. Disposable mounts and scoped NAS fixture data remain present for review. No production rollout or subsequent engineering milestone is implied by this completion recommendation.
