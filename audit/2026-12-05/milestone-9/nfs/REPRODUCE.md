# Actual NFS qualification and reproduction

The scope is only Vault's dedicated `10.4.100.200:/Multimedia/m9-qualification`, mounted at `/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/network`. The valuable parent share and other NAS directories are excluded. No NAS service interruption, permission reconfiguration, capacity test or privileged build-account operation is permitted. The separate 16 MiB ZFS fixture remains the capacity-test environment.

Administrator `nfsstat -m` confirms NFSv4.1/TCP, hard, `sec=sys`, close-to-open consistency, 65536-byte read/write/readdir sizes, readahead=1 and the full parameters in `fixture-and-scope.json`. Jail-side `df -T` recognizes the exact export; ordinary write/read/fsync/rename/delete probes pass. `getfacl` reads NFSv4-style ACLs inside the dedicated fixture. `nfsv4acls` is not an accepted input option to `mount_nfs`: an initial proposed restore command was rejected, then corrected without modifying the NAS. Reported capabilities must not be blindly converted into mount options.

## Clean mounted start

Use the accepted corrected private dependencies and unchanged M9 engine binary:

```sh
cd /repos/azuracast-bsd
C=/home/anne/.cache/azuracast-qualification/application
python3.12 tests/NativeStorage/run.py $C/milestone6/profile --checks nfs --engine $C/milestone9/engine-target/release/azuracast-engine --icecast $C/milestone5d/icecast-source/icecast-2.5.0/src/icecast --vendor $C/milestone5e/vendor/autoload.php
```

The setup writes generated audio only into a unique `network/nfs-lifecycle-*` directory while the mount is present. Application station media/playlist entities are seeded by the accepted PHP fixture; the real scheduler and authenticated callbacks select and resolve tracks. No substituted responses or manual queue entries are used. A separate local private PostgreSQL instance, Valkey and temporary Supervisor stack are created for this run.

The NFS copy probe terminates only its own disposable PHP copying process after at least 65536 bytes have actually reached an NFS staging file. The valid destination remains byte-for-byte unchanged. After the process lease is released, an artificially aged orphan is removed by the real janitor, and a complete retry atomically replaces the destination. This proves process-interrupted copying on actual NFS, not a physical network or server failure.

## Administrator phases

The runner signals `ADMIN READY` and writes `$C/milestone9/nfs-phase.json`. Each phase permits 1800 seconds for administrator intervention. Readiness is distinct from completion; do not perform a later operation until its signal.

1. `UNMOUNT_BEFORE_STARTUP`: administrator performs the ordinary unmount below. Do not force a busy mount. The application must retain catalogue/memberships, reject guarded writes and start station B independently while station A's media is unavailable.
2. `REMOUNT_AFTER_STARTUP`: restore with the parameter-preserving command below. The runner requires a fresh successful authenticated NFS copy callback and decoded station A frequencies on MP3 and HLS, then compares catalogue/membership identities.
3. `UNMOUNT_DURING_BROADCAST`: repeat the ordinary unmount. Confirm failed media callbacks, preserved catalogue/playlists and independent station B audio. The administrator also confirmed the generated library did not appear in the inaccessible underlying host directory.
4. `REMOUNT_DURING_BROADCAST`: restore again; require fresh callbacks, decoded station A recovery and original identities. Leave all disposable mounts present.

```sh
umount /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/network
```

```sh
mount -t nfs -o nfsv4,minorversion=1,tcp,hard,sec=sys,rsize=65536,wsize=65536,rw,noexec,nosuid 10.4.100.200:/Multimedia/m9-qualification /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/network
```

Preserve any additional existing verified options. Normal close-to-open behaviour remains enabled; do not add `nocto`. Confirm negotiated parameters with host-side `nfsstat -m`. These commands are executed only by the administrator, never by the build account or agent.

## Recorded attempt and continuation

`preflight/` retains actual filesystem recognition, killed-copy protection, complete retry, mounted catalogue and first-unmount retention results. That initial attempt stopped on a test-only `PermissionError`: its probe incorrectly assumed the underlying directory could be inspected. It is not a complete broadcasting pass or an application defect.

The corrected guard probe invokes the actual application filesystem and requires its unavailable-storage rejection. The administrator independently confirmed `No underlay library created`. No underlay permissions were changed. The continued application run used a new isolated PostgreSQL instance, seeded its own initial catalogue and reused only the already generated NAS files after verifying identical expected audio hashes. Row-identity preservation is demonstrated within that continued database, not asserted across the two database instances.

The exact continuation command was the clean-start command above with this environment prefix:

```sh
env M9_NFS_RESUME_FIXTURE=/home/anne/.cache/azuracast-qualification/application/milestone6/profile/lifecycle-runs/lifecycle-4pi0yms5/fixture-private.json python3.12 tests/NativeStorage/run.py $C/milestone6/profile --checks nfs --engine $C/milestone9/engine-target/release/azuracast-engine --icecast $C/milestone5d/icecast-source/icecast-2.5.0/src/icecast --vendor $C/milestone5e/vendor/autoload.php
```

Set that variable for the invocation only; it is a private-run fixture reference, not production configuration. The complete recovery run is `lifecycle-d3ejqt2p`; its log, original source hashes, executed harness snapshot, binary/environment manifests, callback wire observations, PostgreSQL history/queue/catalogue snapshots and four decoded captures are archived under `recovery/`.

The running harness's advisory restore string still contained the rejected option when the administrator supplied the correction. `executed-nfs.py` preserves that exact source; `harness-advisory-correction.diff` shows the sole later string correction. No running assertion was weakened or changed. Administrator confirmations and `operator-command-correction.json` record the actual successful command.

## Timing and limits

The runner's complete recovery observations were 49.13 seconds after startup restoration and 32.95 seconds after active-broadcast restoration. Individual MP3/HLS observations and first fresh-copy times are in `nfs-results.json`. Successful NFS callbacks took about 10–12 ms. The configured `resources/error.mp3` lasts 27.52 seconds; callback spacing and delivery evidence are consistent with existing prepared-fallback cycles and buffering affecting recovery. This is an explicitly marked inference, not proof of every internal scheduling delay or a measured NFS kernel stall.

These are decoded listener observations after fresh callbacks, not acoustic remount latency, a universal recovery bound, or a claim that HLS buffered duration equals elapsed time. Prepared audio may bridge an outage. Actual completed history rows retain exact 352800 emitted frames for eight-second media, with correct station ownership and unique occurrence identities.

Administrative unmount/remount does not qualify a disconnected cable, NAS outage, packet loss or stalled hard-mounted kernel request. Hard NFS can block beyond application timeouts. Those remain later production qualification and operational design gates. No extended endurance, long-form music, external SFTP/Dropbox/S3 deployment or UFS claim is inferred. Existing accepted regression evidence remains valid because product sources, dependencies and engine binary were unchanged; the extended driver's default catalogue case was also rerun successfully.
