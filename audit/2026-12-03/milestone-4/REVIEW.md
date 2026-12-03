# Milestone 4 — Native end-to-end broadcast baseline

**Date:** 3 December 2026  
**Status:** Scoped native qualification completed. Production readiness and upstream parity are not claimed.  
**Authoritative checkout:** `bsdbuild:/repos/azuracast-bsd`  
**Branch:** `milestone4/native-broadcast-baseline`  
**Starting revision:** `07f8e218a6ec9b19e5b3c6b572b675425eea8bab`  
**Qualified harness revision:** `128013098bb5d91bcb09fabf5556e80a3354e065`  
**Final implementation/workflow revision:** `d259b9a5e5f478f0cdaea38df56a742244fce31a`

## Result

The existing release engine delivered real MP3, AAC and Ogg Vorbis through native Icecast and
AAC HLS through a loopback HTTP server. FFmpeg clients decoded each output and identified the
fixture sequence AutoDJ, live source, then AutoDJ again. A second station remained independent.
Metadata titles reached all three Icecast formats. Icecast restart, HLS filesystem failure
and a frozen native encoder were exercised without stopping healthy outputs.

No engine implementation, DSP, codec architecture, PHP application, storage subsystem or
database was changed. The milestone adds qualification tooling, records the corrected governing
[project directive](../PROJECT-DIRECTIVE.md), and corrects workstation tasks. Existing milestones
and the stable upstream reference at `f8b98eb07aa218ab240b9021b7d4fd56c785deea` are preserved.

## Native results

| Check | Result and evidence |
|---|---|
| Release build | `cargo build --release --locked` passed; [build transcript](build-release-native.txt). |
| Rust suite including FFmpeg | **110 passed, zero failed, zero ignored**; [transcript](unit-tests-native.txt). The two formerly ignored FFmpeg cases executed with native FFmpeg available. |
| Existing native process regressions | **22 passed** against the release binary; [transcript](process-regressions-native.txt). |
| End-to-end broadcast assertions | **16 passed, zero failed**; [results](results-native.json), [transcript](qualification-native.txt). |
| MP3, AAC and Ogg listeners | Each decoded at least 28 seconds, including both AutoDJ tones, the live tone and return to AutoDJ in order. |
| AAC HLS client | Decoded 28 seconds via HTTP playlist/segment requests with the same source-switch sequence. |
| Metadata | Explicit title update observed independently on the MP3, AAC and Ogg mounts. This does not qualify every metadata field or HLS timed metadata. |
| Separate station | Its 330 Hz fixture decoded independently while station one used 440/660 Hz AutoDJ and 880 Hz live input. |
| Icecast failure | Server A was stopped for three seconds and restarted. Its MP3 mount reappeared about **1.06 seconds after restart readiness**; a new listener decoded recovered audio. Server B's station and station one's HLS kept decoding. This is one observation, not a recovery-time guarantee. |
| HLS storage failure | Replaced the HLS directory path with a regular file for six seconds, observed encoder failure/retry, restored the directory, and decoded recovered HLS. Same-station Icecast playback remained healthy. |
| Encoder stall | Froze the separate 192 kbit/s FFmpeg output encoder for six seconds. Same-station and other-station listeners continued; metadata control was applied in **101.4 ms** in this run. |
| Nonreading connection | A fixture receiver acknowledged the source handshake and stopped consuming audio. Healthy outputs continued for roughly 71 seconds. Unknown TCP buffering prevents claiming that this alone exhausted every buffer; freezing the encoder supplied the deterministic PCM-consumer stall. |
| Shutdown and cleanup | Both engines exited zero on SIGTERM. All 31 observed engine/encoder process identities were absent after cleanup; [resource summary](resource-summary.json). |

Signal checks use decoded mono 8 kHz float PCM: finite samples, expected fixture tones and order,
adequate signal level, no clipping above the fixture ceiling, and no silent 100 ms analysis
windows after the initial 500 ms in these captures. These checks do not prove sample-perfect
transitions, bounded network arrival jitter, perceptual transparency or hard real-time behavior.

## Environment and dependency identity

Qualification ran unprivileged on native FreeBSD 15.1-RELEASE-p7 amd64 with **FFmpeg 9.0.2** and
**Icecast 2.5.0**. The private dependency set contains 119 package archives, identified by native
package version and SHA-256 in [package-identities.json](package-identities.json). FreeBSD pkg
verified repository package digests; archives were extracted without installation hooks,
system package registration, account creation or rc service changes.

All services used dynamically selected loopback high ports. Runtime files, fixture media,
decoded captures and original transcripts remain under the build user's external qualification
cache. No production service, database, host network, certificate, mount or operational jail
was changed. MariaDB is not used by this broadcast harness.

[native-environment.json](native-environment.json) records the source revision, exact binary
and lock identities. The native Cargo lock bytes match the HEAD blob exactly. Its SHA-256 is
`6e80d35629c511b81652b82d0f74d64022ba9fb82223480c69c56256bd2e0590`; the earlier recorded CRLF
working-copy hash is not substituted for this native identity. No engine dependency content
changed. The pre-existing Composer lock difference is CRLF-only and remains untouched.

## Resource observations

| Workload | Peak engine RSS | Peak engine plus its encoder RSS sum |
|---|---:|---:|
| Station 1: MP3, AAC, Vorbis, AAC HLS and nonreading MP3 target | 41.8 MiB | 275.6 MiB |
| Station 2: one MP3 output | 31.9 MiB | 78.5 MiB |

The respective maximum `ps`-reported engine CPU observations were 15.2% and 15.8%. These are
decayed process usage values, not interval CPU measurements. Resource sampling occurred once
per second. RSS sums include shared pages repeatedly and exclude Icecast/client processes.
Six-second synthetic files do not establish memory use for long recordings, production capacity,
leak freedom or performance relative to Liquidsoap. [Raw observations](resources-native.json)
and [summary](resource-summary.json) retain the measurement limits.

## Ogg timing diagnostic

The Vorbis listener decoded the intended audio and source-switch order, but emitted timestamp
discontinuity and non-monotonic DTS warnings at chained-stream boundaries. The 28-second request
produced about 28.10 seconds of decoded PCM. These observations prevent a claim of fully qualified
Vorbis timeline behavior or universal player compatibility.

An independent control concatenated two FFmpeg-generated six-second Vorbis files with distinct
serial offsets, without the Rust engine. It also decoded successfully, emitted one warning of
each class, and produced 12.013 seconds for a 12-second request. This reproduces the warning class
without the engine; it does not prove that every warning or excess frame in the live test is
harmless. Preserve [listener diagnostics](ogg-listener-diagnostics.txt),
[control result](ogg-chain-reference.json) and [control decoder log](ogg-chain-reference-decode.txt).
The control is reproducible with `tests/Broadcast/diagnose_ogg.py`.

## Development workflow and commits

| Commit | Change |
|---|---|
| `fa9ad4286` | Add private package provisioning, real broadcast harness, Ogg control, reproducible procedure, corrected project directive and FreeBSD-authoritative workstation tasks. |
| `128013098` | Require resource sampling evidence, propagate teardown failures to the qualifier exit status, and ignore Python bytecode. |
| `d259b9a5e` | Use blocking I/O for rsync through Windows OpenSSH. A completed transfer with the former nonblocking arrangement left its WSL wrapper waiting; transferred bytes were verified before terminating that owned wrapper. A forced transfer with blocking I/O completed with exit zero. |

The final broadcast run tested committed harness revision `128013098`; the subsequent workflow
commit changes no engine or harness source. Engine source is unchanged from the starting revision.
[source-hashes.json](source-hashes.json) identifies the delivered scripts, task file and directive.
Build/Test now run on FreeBSD without an upload prerequisite. Mirror Preview and Mirror both run
FreeBSD-to-Windows, exclude Git/editor/build/dependency state, and request no deletion. Unrelated
editor files are preserved. No GitHub push is performed.

Development-run failures are retained in [harness-development-failures.json](harness-development-failures.json).
One eight-second recovery sample did not contain half a second of both alternating tones; the
recovery assertion now requires a valid known tone, while the separate 28-second baseline still
requires all tones and their transition order. A second harness issue used Linux-style combined
empty headers in FreeBSD ps formatting, preventing process identification/resource sampling.
Separate output fields corrected that issue. These were harness defects, not demonstrated engine
defects. The final committed run passes all assertions with nonempty resource samples.

## Remaining gaps and milestone boundary

- Callbacks are controlled HTTP fixtures. PHP-generated engine configuration, real scheduler and
  queue semantics, HTTP authorization, Vue workflows and database-backed broadcast feedback remain
  application-integration work.
- Live metadata updates, recording delivery, HLS timed metadata and a broader client/device matrix
  remain unfinished or unqualified. Browser, mobile, hardware and viewer playback were not tested.
- Ogg chain timing needs focused packet/frame and player analysis before declaring timeline parity.
- Long soaks, sustained queue overload, complete sink deadline/recovery policy, production-scale
  capacity and equivalent upstream Liquidsoap benchmarks remain outstanding.
- PostgreSQL, bounded remote-media staging, incremental file preparation, trusted proxies/TLS,
  production packages, native service identities, fresh privileged installation and upgrade/restore
  qualification remain separate workstreams.
- Storage regressions were not repeated: this milestone changes no storage implementation and
  preserves their previous qualification scope.

The next recommended work is PHP-to-engine integration and secure configuration qualification,
with a separately reviewable PostgreSQL investigation. Keep the existing implementation as the
baseline; neither successful short broadcasts nor the Ogg diagnostics justify a broad rewrite.
Stop here for milestone review before undertaking graph, scripting, codec-sharing or other broader
architectural changes.
