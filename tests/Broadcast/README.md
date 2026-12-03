# Native broadcast baseline

Run only in the authoritative FreeBSD development checkout as its unprivileged build user.
All services bind loopback on dynamically selected high ports. Packages, media, private
configuration, listener captures and runtime evidence live in an external user-owned cache.
No package installation scripts, rc services, host networking, production databases or
production application configuration are used.

## Procedure

```sh
python3.12 tests/Broadcast/provision_native.py "$HOME/.cache/azuracast-qualification/broadcast"
cargo build --manifest-path engine/Cargo.toml --release --locked
env PATH="$HOME/.cache/azuracast-qualification/broadcast/bin:$PATH" \
  cargo test --manifest-path engine/Cargo.toml --release --locked -- --include-ignored
python3.12 tests/Broadcast/qualify.py "$HOME/.cache/azuracast-qualification/broadcast"
```

The first provisioning run fetches FFmpeg, Icecast and their dependencies from the native
FreeBSD package repository, whose package digests are verified by pkg. Extraction runs no
installation hooks. Later runs verify the saved archive set and hashes; use a new cache
directory for an intentional dependency refresh. Private wrapper scripts set runtime library
paths. Build/test binaries and qualification scripts must refer to the same recorded revision.

The qualifier starts the real release engine, native FFmpeg encoders/decoders, two Icecast
servers and a loopback HLS HTTP server. HTTP callback fixtures provide deterministic media,
metadata and DJ authentication; they do not execute the PHP scheduler or prove its authorization.
The two stations have distinct known-tone fixtures. A live MP3 source introduces a third tone,
and decoded clients must observe AutoDJ, live audio and return to AutoDJ in that order.

Checks include MP3/AAC/Ogg audio and Icecast titles, AAC HLS client playback, a second station,
server disconnection/reconnection, HLS filesystem failure/recovery, a nonreading output and
a deliberately frozen real encoder. Engine and descendant resource samples are observations,
not capacity targets or a comparison with upstream. Test-specific tone/RMS/silence thresholds
are fixture checks, not a complete audio-quality standard or hard real-time guarantee.

Each run preserves results, process/event identities, source and binary identity, process
resource observations, service logs and decoded PCM. Keep failed runs as diagnostic evidence;
do not turn skips or expected errors into successful qualification. Listener decoder diagnostics
must be reviewed separately even when decoded-signal assertions pass. In particular, chained
Ogg may trigger FFmpeg timestamp messages; retain these for explicit investigation.

The harness owns and terminates its processes. This is not a production installation,
cross-account permission test, browser/player compatibility matrix, PHP integration test,
long soak, production TLS/reverse-proxy test or upstream performance comparison.

## Workstation tasks

`.vscode/tasks.json` builds and tests the authoritative FreeBSD checkout directly over SSH.
Build/Test must never depend on a Windows-to-FreeBSD upload. `FreeBSD: Mirror Preview` shows
the proposed FreeBSD-to-Windows rsync changes; inspect that output before `FreeBSD: Mirror`.
No deletion is requested. Git/editor state, build artifacts and dependency directories are
excluded. Apply any workstation task-file update separately so unrelated editor settings
are preserved. Development-specific paths in these tasks are not product installation defaults.
