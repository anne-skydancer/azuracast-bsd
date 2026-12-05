# M9 reproducible native qualification

Run in the existing unprivileged FreeBSD checkout, with the accepted corrected private M6 dependency profile and accepted M5D patched Icecast. No production service, system package installation, root access or infrastructure database is involved. The private bootstrap creates a new PostgreSQL data directory, Unix socket, configurable unused ports and disposable roles/databases for every application run. Reuse accepted dependency preparation; do not reconstruct the historical MariaDB harness.

```sh
cd /repos/azuracast-bsd
C=/home/anne/.cache/azuracast-qualification/application
PHP=$C/milestone6/profile/bin/php
VENDOR=$C/milestone5e/vendor/autoload.php
ENGINE=$C/milestone9/engine-target/release/azuracast-engine
ICE=$C/milestone5d/icecast-source/icecast-2.5.0/src/icecast
python3.12 tests/NativeStorage/prepare.py
CARGO_TARGET_DIR=$C/milestone9/engine-target cargo build --release --manifest-path engine/Cargo.toml
CARGO_TARGET_DIR=$C/milestone9/engine-target cargo test --manifest-path engine/Cargo.toml
$PHP tests/Storage/run.php $C/milestone5e/storage-deps/autoload.json
$PHP tests/NativeStorage/providers.php $VENDOR $C/milestone9/provider-results.json
python3.12 tests/NativeStorage/run.py $C/milestone6/profile --checks catalogue --engine $ENGINE --icecast $ICE --vendor $VENDOR
python3.12 tests/NativeStorage/run.py $C/milestone6/profile --checks storage_audio --remote-library --engine $ENGINE --icecast $ICE --vendor $VENDOR
python3.12 tests/AudioTiming/offline.py $ENGINE $C/milestone9/offline
```

`prepare.py` reads immutable accepted source at `be0dbeb03e4c05e93adc8b7a0466d605491552cd` and writes renamed comparison classes into the private cache, with original hashes. It does not modify accepted sources. The catalogue runner reproduces accepted recording collision/capacity defects alongside corrected behaviour using actual PostgreSQL. `nested.php` uses real directories plus explicit boundary doubles, not a database or actual mount. `providers.php` uses the real SFTP stream wrapper with a connection double and constructs the actual Dropbox client without contacting external services. `s3_fixture.py` and `library_server.py` are explicitly controlled loopback HTTP object-storage protocol fixtures, not a cloud provider deployment.

`reproduce/focused.py`, `batch.py`, `final_short.py`, `final_storage.py`, `static.py` and `frontend.py` retain the exact invoked commands. Copy them to the qualification cache before rerunning, or execute the recorded commands directly. `native/*commands.json` records actual arguments, exit codes and durations. Reversible standalone filesystem tests require a new output directory per invocation; the focused driver supplies one. The accepted M4/M5C/M5D/M7/M8 controls remain unchanged; `tests/NativeStorage/regressions.py` retains the accepted M8 versioned feedback adaptations and only selects the M9 native binary/dependency profile.

## Administrator-operated filesystems

The actual nullfs fixture base is `$C/milestone9/mount-fixtures`, visible on the host as `/jails/build-bsd` plus that jail path. The administrator established `source -> rw` (rw), `source -> ro` (ro), and `source -> catalog/nested` (rw). Verify from the jail using `tests/NativeStorage/mount_checks.php`; compare source visibility, inode/device and actual denied read-only writes. Restricted mount-table visibility (`security.jail.enforce_statfs=2`) is not evidence that these mounts are absent; device boundaries are verified separately.

```sh
python3.12 tests/NativeStorage/run.py $C/milestone6/profile --checks mount_recovery --engine $ENGINE --icecast $ICE --vendor $VENDOR
```

The runner must first report its administrator phase. On the host, the administrator alone performs the paired operation below; no extra build-user privileges are needed:

```sh
umount /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/catalog/nested && sleep 12 && mount_nullfs /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/source /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/catalog/nested
```

Keep `rw` and `ro` mounted. The focused run observes both transitions, retains PostgreSQL catalogue/playlist identities, verifies station B's independent decoded audio and station A's audible recovery, and leaves the mount restored. The initial longer four-phase run timed out waiting for its last administrator restoration; its earlier startup/interruption observations remain investigation evidence. The focused complete cycle supersedes that final recovery gap. Do not report the initial run as a complete pass.

The separately administrator-provisioned capacity fixture is `mount-fixtures/capacity`, dataset `gatekeeper/jails/build-bsd-m9-capacity`, 16 MiB quota, compression/dedup disabled, anne-owned and rw, with execution/setuid disabled. The test refuses a nonseparate or larger-than-20-MiB filesystem, caps its filler at 32 MiB, operates in its own random directory and removes its files. The source remains in the private cache outside the constrained filesystem.

```sh
$PHP tests/NativeStorage/capacity.php $VENDOR $C/milestone9/mount-fixtures/capacity $C/milestone9/capacity-results.json
```

Actual observed failure: `fwrite(): Write of 65536 bytes failed with errno=69 Disc quota exceeded`. The original destination survives and partial staging is removed. Reclamation after unlink is asynchronous on ZFS; the test waits boundedly for actual free capacity before retrying instead of bypassing admission or claiming immediate recovery.

Actual NFS administrative unmount/remount qualification is complete. See `nfs/REPRODUCE.md` for the scoped Vault export, verified negotiated parameters, exact commands, test-only probe/command corrections and complete recovery evidence. It does not qualify physical network failure or stalled hard-mounted I/O.

## Evidence interpretation

`control-results.json`, per-run source/binary manifests, `qualified-source-hashes.json`, `binary-hashes.json`, dependency versions and command ledgers bind results to their native environment. Earlier-candidate differences are retained explicitly; final focused checks cover the later repairs. Raw listener PCM is losslessly compressed with both raw and compressed SHA-256 values in `audio-artifacts.json`. MP3/HLS application listeners use s16le mono 8000 Hz; M4 control PCM uses f32le mono 8000 Hz; timing `.f32` uses f32le stereo 44100 Hz. HLS decoded duration must not be used as acoustic elapsed time.

Raw private configurations, credentials and database clusters are excluded from the repository. Selected manifests are redacted; known private credential values are scanned before archiving. `artifact-sha256.json` covers archived evidence. Accepted audit trees, original test assertions, lockfiles and preserved baseline binaries are verified unchanged. A pre-existing native CRLF-only change in `tests/Broadcast/.gitignore` is excluded from commits and synchronization.

No extended endurance, production capacity, real music library, actual UFS filesystem, external SFTP/Dropbox deployment, power-loss recovery or native live-recording production is inferred from these short runs. Those are distinct subsequent qualification or feature-completion requirements.
