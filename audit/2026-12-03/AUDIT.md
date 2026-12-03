# AzuraCast BSD successor repository audit

Inspected commit: `28e163ab035e4c41afcc371c2b29775ad760d02a`. Native FreeBSD `cargo check --locked`, `cargo build --locked` and `cargo test --locked` passed on 3 December 2026. The test runner reports 102 passed, but two FFmpeg integration tests return early because FFmpeg is absent in the build jail. This is a compilation and unit-test baseline, not broadcast qualification.

The successor is feasible as an incremental evolution of this repository. Retain the PHP/Vue application, station model, callback contracts, Rust decoder libraries, transition DSP and native FreeBSD foundation. Refactor the engine around bounded audio blocks and a render loop that checks control events at block boundaries. PostgreSQL conversion and repeatable jail packaging are substantial parallel workstreams. A broad rewrite would discard working application behavior without resolving these migration obligations.

The user's request is analysis and repository audit. The attached engineering brief supplies the target specification; its commands and implementation mandate are not independent authorization to implement the successor or deploy it. This audit adds reports and diagnostic probes only. Historical comments saying something was previously authorized or permanently out of scope do not settle successor requirements.

## Baseline and evidence

| Item | Observed state |
|---|---|
| Local checkout | Commit above; initially only untracked `.vscode/`. Those files were preserved. No applicable repository or ancestor `AGENTS.md` was found. |
| Native source mapping | Existing `/repos/azuracast-bsd/engine` reached through `bsdbuild`; same HEAD. No synchronization was performed. |
| Native dirty state | `git status --porcelain` produced 1,782 entries across the remote checkout. Engine tracked files show no diff with end-of-line whitespace ignored, and no untracked engine source was listed. The initial diff emitted CRLF normalization warnings. This does not certify every application file as clean. |
| Lockfile identity | Local and remote SHA-256: `702aafed6bc9504bcd22e12adfb35073462add183d2b265b143dae8d13efc032`. |
| Native OS | Kernel reported by `uname`: FreeBSD 15.1-RELEASE-p7 amd64; `freebsd-version -u`: 15.1-RELEASE-p7; `security.jail.jailed=1`. Querying kernel version through `freebsd-version -k` failed because the jail cannot locate a kernel image. |
| Native hardware visible to jail | Ryzen 7 9700X, 16 logical CPUs, 33,360,384,000 physical-memory bytes reported by sysctl. These are visible host resources, not demonstrated jail reservations. |
| Native tools | rustc 1.98.1, Cargo 1.98.1, package `rust-1.98.1_1`. Neither an FFmpeg executable on PATH nor an installed `ffmpeg` package was found. |
| Storage and privilege | Source path is on a nullfs mount. Connected as an ordinary non-root user. ZFS ownership/layout, VNET configuration and jail resource caps were not established. Reported process limits include unlimited memoryuse/vmemoryuse. |
| Windows tools | Windows 11 Pro 10.0.26300, rustc/Cargo 1.100.0, FFmpeg 9.0.2 Gyan full build. Windows tests are supplemental evidence, not a substitute for the target system. |
| Native tests | 102 reported passed, zero failed, zero formally ignored. Two tests print an explicit FFmpeg-unavailable message and return successfully. |
| Windows tests | 102 passed, zero failed. FFmpeg smoke tests executed with FFmpeg available; they check output presence, not listener decoding or sustained playback. |
| Existing automation | `.github/workflows/default.yml` runs PHP lint/static checks and Node checks/build preparation; it has no Rust or native FreeBSD qualification job. No VS Code build tasks were present in the file inventory. |

Raw evidence: [native build and tests](native-baseline.txt), [native environment](freebsd-environment.txt), [Windows tests](windows-tests.txt), [runtime probes](runtime-probes-windows.json), [native disabled-harbor probe](disabled-harbor-freebsd.txt), [resampler results](resampler-results.txt). Timings in these files came from warm development builds or short diagnostics; they are not performance targets.

## Findings in priority order

### Disabling live input terminates the whole station engine

**Critical, reproduced on FreeBSD and Windows.** [main.rs](../../engine/src/main.rs), `run`, lines 204 and 284–309, always spawns and selects on the harbor task. [harbor.rs](../../engine/src/harbor.rs), `run_harbor_listener`, returns immediately when disabled. Its normal return wins the select, ends `run` and exits the process with code 0. A station without streamers therefore loses its AutoDJ engine. Listener bind failure also returns through the same path instead of producing a deliberate failure exit.

The native probe logs “harbor listener task exited unexpectedly”, “shutting down” and `engine_exit_code=0`. Fix task supervision so a disabled optional component is not treated as an engine-ending event; distinguish requested shutdown from essential-task failure. Add a process-level startup regression test. The existing unit suite does not catch this.

### Live resampling depends incorrectly on packet boundaries

**High, reproduced against the actual Rust wrapper on Windows.** [decode.rs](../../engine/src/decode.rs), `StreamResampler::new/process`, lines 347–379, constructs a fixed-input resampler with 1,024-frame input size and calls `process_partial` for every arbitrary live packet. Rubato 0.15.0's implementation pads short inputs and takes only the first required frames from oversized inputs. It does not accumulate arbitrary packets as this wrapper's comments claim.

[resampler-probe.rs](resampler-probe.rs) invokes that wrapper with exactly 49,152 input frames at 48 kHz, converting to 44.1 kHz:

| Input frames per call | Total output frames |
|---|---:|
| 512 | 90,197 |
| 1,024 | 45,039 |
| 2,048 | 22,459 |

Different packetization must not double or halve output duration. Ordinary resampler delay/tail accounting cannot explain these factors. The nominal duration ratio predicts about 45,158 output frames before choosing a precise delay/flush convention. The wrapper also exposes no end-of-stream flush method, and `run_live_decode` ends on `ResetRequired` without resetting the decoder.

Retain Rubato provisionally; replace this wrapper's input accounting with bounded accumulation, exact consumption and explicit flushing. Compare complete PCM against a reference for irregular packet sizes, short files, sample-rate changes and decoder resets. These numerical results are a wrapper diagnostic, not measured live-DJ playback on FreeBSD.

### Control operations are acknowledged while a whole track body continues playing

**High, skip delay reproduced on Windows; live/metadata implications traced in source.** [pipeline.rs](../../engine/src/pipeline.rs), `run`, `advance_from_autodj` and `paced_write_frame_range`, lines 233–256, 526–545 and 686–720, checks skip and live transition state outside the loop that emits the track body. Emitting in 100 ms chunks yields the Tokio executor, but never returns to those control checks until the body finishes.

The probe plays a 12-second file, sends `/skip` after one second of PCM, receives HTTP 200, and observes another two seconds of PCM with no “abandoning remainder” action. The information-level log records receipt of the request. The source predicts delay until the current body ends, potentially minutes, and may apply the pending skip to the following track. Metadata overrides share this outer-loop polling problem. The live-ready priority check at line 554 can select live at the transition point, but does not interrupt an already-running body promptly.

Render one bounded block per state-machine step and process control/priority changes between blocks. Define accepted versus applied responses and request IDs. Preserve the existing intended priority order while testing exact takeover and disconnect timing.

### Feedback and optional processing can stop audio delivery

**High, feedback stall reproduced on Windows.** [pipeline.rs](../../engine/src/pipeline.rs) awaits `FeedbackDedup::maybe_send` at startup and transitions; [feedback.rs](../../engine/src/feedback.rs), line 65, awaits the HTTP call. [callbacks.rs](../../engine/src/callbacks.rs) permits a ten-second feedback timeout. A test callback delayed by two seconds leaves the PCM sink at zero bytes one second into the callback; after it returns, PCM production catches up to approximately elapsed stream time.

This violates the requirement that a stalled callback cannot stop delivery. Separately, `autodj::resolve_and_prepare` performs synchronous file decoding/preparation inside `tokio::spawn`, occupying an async worker; it is not placed in `spawn_blocking`. The optional raw PCM debug sink uses synchronous filesystem writes on the render path. `StereoToolProcessor::process` awaits subprocess input/output without a deadline on that same path.

Move callbacks, file work and external processing behind typed bounded interfaces. Background execution alone is insufficient: preserve ordering, cancellation, event identity and retry/dedup behavior. Use a precomputed loudness-analysis cache or a bounded-memory analysis pass before playback if whole-track integrated loudness must be preserved; replacing it silently with a running AGC would change behavior.

### Audio retention is proportional to file duration and live ingress is unbounded

**High, established by ownership and allocation paths; production growth rate not measured.** [decode.rs](../../engine/src/decode.rs), lines 34, 90–137, retains all decoded packets, creates stereo planes and resampled output, then interleaves a complete track. [prepare.rs](../../engine/src/prepare.rs) can allocate another trimmed copy and measures whole-track loudness. Current and prefetched successor tracks can coexist in [pipeline.rs](../../engine/src/pipeline.rs).

At 44.1 kHz stereo float32, one five-minute PCM vector alone is 105,840,000 bytes; two are about 202 MiB before decode/resample intermediates and process overhead. One hour is 1,270,080,000 bytes per vector. These are calculations, not observed RSS values.

[harbor.rs](../../engine/src/harbor.rs), lines 546 and 710, sends decoded live packets into an unbounded channel. The producer's send does not wait for playback. Retention can increase when ingress outruns consumption, the render path stalls, or live waits behind AutoDJ. `buffer_secs` and `max_buffer_secs` are parsed/logged rather than enforced. [queue.rs](../../engine/src/queue.rs), `TrackQueues::push`, also accepts unlimited request URIs; metadata overrides use an uncapped map.

Replace track-sized ownership with fixed-capacity blocks, a bounded decode-ahead budget and bounded transition windows. Bound every queue by frames/bytes and admission count as appropriate, including remote-media disk staging and pending callback tasks. Keep the existing whole-file decoder only as an offline reference while the streaming implementation is qualified.

### The existing audio clock is useful but lacks a bounded late-audio policy

**High, static analysis plus the callback-stall probe.** [pipeline.rs](../../engine/src/pipeline.rs), `StreamClock`, uses monotonic Tokio `Instant` and an integer `u64` emitted-frame total. It converts the absolute total to seconds, avoiding accumulation of per-chunk floating-point durations. Retain this basis.

When late, `pacing_sleep_duration` returns zero repeatedly until the frame total catches up. There is no cap on burst size or explicit late/drop/rebase policy. `pace` advances the counter before processing and writing, despite comments describing a post-write commit. A blocked processor/file sink therefore makes the counter differ from completed output. Current tests validate arithmetic, not long-run deadlines, stalls, clock adjustments or schedule behavior.

Specify rendered/submitted/delivered accounting separately, and define maximum tolerated lateness plus recovery behavior. Use integer/rational conversion for deadline calculation if required by the chosen contract. Keep civil schedule time separate from monotonic audio time. Silence during fetch gaps is already intentional behavior; it is not a general underrun policy for all failure paths.

### Output fan-out already isolates tasks but stalled sinks lack write deadlines

**High, source-traced; stalled-sink fault injection remains required.** [main.rs](../../engine/src/main.rs), line 216, uses a 64-message broadcast ring carrying shared PCM vectors. [output.rs](../../engine/src/output.rs), `run_output_once`, gives each target its own task/FFmpeg process and drops past messages through `Lagged`. A blocked output therefore does not directly backpressure the render task through this channel. With current maximum 100 ms chunks, the ring holds at most approximately 6.4 seconds / 2,257,920 PCM bytes, excluding headers, retained in-flight clones and children.

The source handshake already has a timeout at line 633; it should be retained. The ongoing `stdin.write_all` at line 705 and stdout-to-socket copy have no write-progress deadlines. A task awaiting stdin inside its select branch does not simultaneously service metadata or completion events. HLS has the same unbounded write wait. A receiver can remain wedged despite the bounded broadcast history. Reconnection uses a fixed five-second delay without jitter or shared cancellation. Resubscription starts fresh attempts, but there is no explicit policy for stale PCM already in pipes/kernel buffers.

Add independent bounded sink state machines, cancellation, progress deadlines and overflow policies. Await and reap children/tasks during shutdown; the current main task drops detached task handles rather than coordinating their termination, and FFmpeg commands do not configure kill-on-drop. Some error paths explicitly kill children, which is useful but incomplete lifecycle coverage. Preserve bounded stderr diagnostics instead of discarding all FFmpeg errors.

### Encoders are duplicated and HLS restart publication needs qualification

**Medium to high, source-traced.** [output.rs](../../engine/src/output.rs) starts one encoder for every local mount/remote, and [hls.rs](../../engine/src/hls.rs) starts one segmenter/encoder per rendition. There is no encoder registry or encoded-packet fan-out. Sharing must occur after PCM processing and before independent muxers/transports, keyed by the complete encoding contract.

HLS currently emits AAC-LC into MPEG-TS, writes a master playlist at startup with `std::fs::write`, and delegates rendition playlists/retention to FFmpeg. Segment filenames use `name_%d.ts`; restarts reuse the namespace and default starting sequence. There is no explicit generation, continuity/discontinuity, reference-safe retention or restart publication policy. A master can be published before its rendition exists. The flags contain `delete_segments`, without `temp_file`; this does not prove that FFmpeg writes live rendition playlists non-atomically—FFmpeg documents temporary publication for ordinary live file playlists even without that flag. Rust's master publication and segment/restart lifecycle still need explicit treatment. See [FFmpeg HLS documentation](https://ffmpeg.org/ffmpeg-formats.html#hls-2).

Keep FFmpeg as the initial native codec/muxer candidate. First qualify independent outputs, then benchmark sharing. Ogg metadata currently restarts chained logical encoders, so metadata policy is part of the sharing key/lifecycle, not merely bitrate and codec.

### Security and operational boundaries need tightening

**High static exposure, not a completed penetration test.** [freebsd/webapp/supervisord.conf](../../freebsd/webapp/supervisord.conf) sets the root supervisor's Unix control socket to mode `0666`. Restrict it to the required service principal/group and audit allowed process controls. Per-station engines share the application account, so separate engine processes do not by themselves establish filesystem/secret isolation between stations.

[AbstractCommand.php](../../backend/src/Radio/Backend/Command/AbstractCommand.php) logs whole callback payloads at debug level; [EngineCallbackAction.php](../../backend/src/Controller/Api/Internal/EngineCallbackAction.php) includes whole payloads in error context. Authentication payloads contain passwords. Redaction needs verification across PHP and Rust rather than assuming API-key headers are the only secret-bearing material.

The harbor header limit is checked before an unbounded `read_line`; a single overlong line can allocate beyond 8 KiB before the next check, and there is no handshake-read deadline or connection admission cap. Session availability is checked before asynchronous authentication and set later, permitting concurrent-auth races in the absence of an atomic reservation. These are source-derived risks requiring dedicated tests.

Config checking is TOML deserialization only. Add semantic checks for finite/ranged durations, nonzero bounded HLS windows, path containment, rendition names, valid output profiles and supported protocols. Outbound source connection construction uses `host:port` string concatenation; bare IPv6 literals need explicit handling and tests. Inbound control/harbor binding already parses `IpAddr` correctly.

## Compatibility inventory

The full historical [engine/SPEC.md](../../engine/SPEC.md) is a useful inventory, but its header calls it a post-cutover historical reference to deleted source. Its bit-for-bit Liquidsoap code-generation requirements are not all meaningful for TOML/Rust. Use it to identify observable behavior, then publish a current versioned contract and resolve inconsistencies through fixtures.

| Behavior | Current assessment | Successor treatment |
|---|---|---|
| PHP station UI, users, roles, media, requests and queueing | Existing application and entity model remain; PHP functional suite not run in this audit. | Retain and test against PostgreSQL. No evidence justifies a new UI framework. |
| Engine TOML, API-key auth and seven reverse callbacks | Implemented across PHP/Rust. Callback client accepts all successful HTTP statuses although comments describe exactly 200. No Rust HTTP contract integration suite found. | Version schema and semantics; fixtures for status/body/error handling. |
| Crossfade/ReplayGain settings from PHP | Actually emitted by `StreamEngine::getCurrentConfiguration`, lines 254–275. README/config comments claiming they are unwired are stale. | Retain wiring; correct documentation later. |
| File playback, cue annotations, gain, smart/normal/disabled fade math | Implemented; parser/DSP/preparation unit coverage. Decoder/resampler lacks direct corpus tests. Window uses `max(fade_seconds, 3)`, rather than the historical 1.5× crossfade duration calculation. | Keep DSP as reference; qualify cue/window/frame counts and clipping against the chosen contract. |
| Whole-track loudness leveling | Implemented with a deliberate change from historical runtime processing; PHP selects a -14 LUFS target for NRJ. | Preserve explicit semantics through analysis cache/pass; target is current behavior, not an agreed successor acceptance target. |
| Skip and metadata override | HTTP handlers and signals exist; application is delayed by track-body control flow. | Repair and test completion latency. |
| Priority requests and live takeover | Fetch order is interrupting requests > live > regular requests > AutoDJ. Prefetch happens at track start, may become stale, and queue entries are consumed before playback. | Re-evaluate at render boundaries; define reservation/requeue/cancel semantics so discarded prefetch does not silently lose requests. |
| DJ auth/disconnect and PHP cooldown | Present, including source-password bypass and PHP scheduling/cooldown logic. Session admission races and async djon/djoff ordering need tests. | Preserve documented outcomes using session IDs and ordered bounded notifications. |
| Live buffer settings | Parsed/logged only; unbounded decoded queue. | Implement bounded buffering with an explicit occupancy/overflow policy. |
| Jingle/fallback metadata | Current queue jingles and error files suppress feedback/output retitling. Historical direct-playlist metadata stripping is a separate behavior. | Preserve both if that authoring path is retained; do not claim one mechanism covers both. |
| Now-playing output | ICY admin updates and chained-Ogg metadata/art are implemented. README's outbound-metadata “not implemented” statement is stale. Metadata watch values have no audio-frame timestamp. | Keep transport mechanisms, attach frame-aligned events and test delayed encoders. |
| HLS | Implemented AAC-LC/TS; declared HE-AAC settings are not carried through. | Make effective codec/profile explicit; qualify restart and sustained clients. |
| Remote relays | PHP writes `protocol = "icecast"` for every remote, discarding transport/adapter distinctions; Rust skips other protocol names. TLS output is not implemented by its raw TCP path. | Preserve or explicitly migrate existing configurations. Never silently send HTTPS credentials over plaintext. |
| Remote URL playlists/streams | PHP QueueBuilder can emit remote stream URLs with schedule duration; Rust resolves every URI through media `cp` then opens a local file. No equivalent remote streaming resolver/duration-enforced source exists. | Treat as a compatibility gap, not as “PHP already handles scheduling”. |
| Civil schedules, interrupting windows, manual AutoDJ, merged/advanced playlists | PHP Scheduler/QueueBuilder implement useful selection logic. Engine config carries no schedule/timezone/manual graph equivalent; historical directly-written source graphs were removed. | Inventory real configurations and specify which side owns each schedule decision and deadline. Test DST, missed events, restarts and prefetch staleness. |
| Autocue computation/cache | Annotation-supplied cues work; computed autocue/savecache loop is not actively implemented, `start_next` is stored but unused. | Keep in parity backlog; no permanent exclusion is authorized by old comments. |
| Live recording, custom scripts, encoder sharing | Missing from current execution path despite historical settings/behavior. | Resolve parity and scripting capabilities explicitly; sharing is a fixed successor requirement where compatible. |
| MasterMe and Stereo Tool | MasterMe is bypassed; optional proprietary Stereo Tool subprocess is still supported. | Default native operation already has no required proprietary processor. Enforce the successor's no-proprietary-dependency policy; evaluate free processing options and report changed behavior rather than substituting silently. |

## End to end traces and boundary contracts

**File:** PHP's queue builder and scheduler populate station queue rows; `NextSongCommand` calls `Annotations::annotateNextSong`, whose event listeners add media path, cue/gain and identity metadata and mark genuine AutoDJ queue entries as sent. Rust `autodj::fetch_next_track` first checks priority queues/live, then calls nextsong; `annotate` parses the URI; `media::resolve_media` calls `cp` even for local storage; PHP's `CopyCommand` materializes a station media path. Rust decodes the complete file, removes temporary materialization, prepares cue/gain/loudness, mixes transitions, paces PCM and broadcasts it. Feedback updates PHP song history/now-playing, while a separate watch feeds listener metadata. Encoders turn PCM into source streams or HLS files; nginx serves HLS. Listener decoding was not exercised end to end.

**Live:** TCP accept → request/header parse → mount/session check → PHP auth (5 s) → HTTP success → detached djon → blocking Symphonia decode worker → channel remix/stateful resampler → unbounded PCM queue → live-ready signal → pipeline selection at its next opportunity → transition/optional processing → normal output fan-out. On decode end, readiness drops, djoff runs asynchronously, then session identity clears. Forced disconnect closes the stored socket. Admission, resampler accounting, queue limits and render-time takeover are the weak boundaries.

**Schedule:** PHP evaluates station-local windows while building expected future queue entries. The engine can fetch the successor at track start and hold it for minutes. There is no engine event with a monotonic frame deadline for a new wall-time window, no invalidation protocol for a schedule edit, and no equivalent of all historical remote/direct source switches. PHP schedule selection alone does not establish exact broadcast-time enforcement.

| Boundary | Ownership and present bounds | Blocking, timeout and recovery |
|---|---|---|
| PHP ↔ engine control | JSON/HTTP; per-station key, two URI VecDeques and metadata map | Returns accepted immediately; no applied acknowledgement or queue admission cap. |
| Engine → PHP | Request-owned JSON/strings; response bodies collected without application size cap | Auth 5 s; general callbacks 10 s; cp 30 s; fixed AutoDJ retry delay. Feedback blocks rendering. No durable ordered outbox. |
| Media → prepared track | Whole owned f32 stereo 44.1 kHz vectors; current plus prefetch and intermediates | Synchronous local filesystem/decoder calls; no render-independent preparation budget. Cleanup is explicit rather than RAII on every cancellation/panic path. |
| Live → renderer | Decoder worker, variable packets, unbounded MPSC | Socket read timeout 60 s; no enforced configured buffer budget. Disconnect/session ordering needs correlation. |
| Renderer → PCM fan-out | 4,410 frames maximum per message, Arc vector, broadcast capacity 64 | Nonblocking ring send; lagging receivers skip history. Optional synchronous file writes can stall all outputs. |
| PCM → encoder → sink | New byte vector per write plus OS pipes/socket buffers and FFmpeg state | Source handshake deadline exists; ongoing pipe/network write deadlines missing. Some explicit kill paths; coordinated teardown absent. |
| Metadata → listeners | Latest-value watch, ICY async tasks or Ogg encoder generations | Supersedes intermediate values; no frame offsets. Bounded per-request art timeout exists, but art response size and total pending metadata tasks need bounds. |
| HLS → nginx/client | AAC-LC TS and rolling playlists on disk | Per-rendition retry; no explicit generation-safe restart policy or overall disk budget. |

## Contemporary Liquidsoap comparison

Access date: **3 December 2026**. Official release page identifies [v2.4.6](https://github.com/savonet/liquidsoap/releases/tag/v2.4.6) as latest stable. A separate shallow source checkout resolves that tag to **`f46fec438704476364db20e9fdff00553eb06e81`**. This audit inspected official source and documentation; Liquidsoap was not installed or benchmarked against this engine.

Upstream AzuraCast main resolved to `96822cbea62c5e51c46181c107aa099c30a7f72e`; its [Liquidsoap setup script](https://github.com/AzuraCast/AzuraCast/blob/96822cbea62c5e51c46181c107aa099c30a7f72e/util/docker/stations/setup/liquidsoap.sh) selects channel `v2.4.6`. The inspected upstream integration therefore selects the same release line; exact installed upstream binary/package provenance was not measured.

| Mechanism and pinned primary source | Useful application to this repository |
|---|---|
| [Frame representation](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/stream/frame.mli) includes media fields, metadata and track marks; [frame settings](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/stream/frame_settings.ml) define a small frame duration. | Use audio blocks carrying timeline positions and boundary events, instead of unrelated whole-track vectors and latest-value metadata. Exact block duration remains a benchmark/design choice. |
| [Clock implementation](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/clock.ml) models synchronization and maximum latency, including output reset when far behind. [Clock documentation](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/doc/content/clocks.md) explains separate domains and buffering. | Keep the current monotonic frame counter, add explicit lag thresholds/recovery and bounded bridges where clocks differ. Do not copy upstream thresholds as agreed targets. |
| [Dynamic requests](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/sources/request_dynamic.ml) separate resolving/prefetch from frame reads, attach metadata/track marks and check skip while filling frames. | Separate bounded request readiness from bounded PCM readiness; ensure skip/control is checked as media advances. |
| [Harbor input](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/sources/harbor_input.ml) applies generator maximum length. [Generator](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/stream/generator.ml) provides overflow/truncation mechanisms. | Give live buffering a hard maximum and explicit overflow semantics. A bounded packet parser alone is insufficient. |
| [Switch](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/operators/switch.ml) distinguishes track-sensitive and insensitive selection. [Cross](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/operators/cross.ml) uses bounded transition source buffers and frame operations. | Encode priority, interruption and transition semantics explicitly in the Rust state machine; preserve existing smart fade decisions while changing storage. |
| [Shared encoding example](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/doc/content/liq/ffmpeg-shared-encoding.liq) encodes once and separately copies encoded audio into outputs. | Share compatible encoded packets; retain independent muxers, queues, transport metadata and reconnect state. |
| [Icecast output](https://github.com/savonet/liquidsoap/blob/f46fec438704476364db20e9fdff00553eb06e81/src/core/base/outputs/icecast2.ml) exposes connection/write timing and error/restart handling. | Make equivalent contracts explicit. Separate clock domains/buffers may be needed for isolation; a source graph does not automatically make every sink harmless. |

These are architectural lessons, not a recommendation to translate the OCaml runtime or implement a general source graph immediately. Liquidsoap source headers use GPL-2.0-or-later; this repository uses AGPL-3.0-or-later. Preserve provenance and review actual copied/derived components before reuse. No upstream implementation code was copied into the product.

## Delivery format contract

| Codec | Current Icecast path | Current HLS path | Required decision |
|---|---|---|---|
| MP3 | FFmpeg libmp3lame → MP3 byte stream | Not implemented | Retain Icecast; packed-audio MP3 HLS is a separate packaging/client qualification option. |
| AAC | Built-in AAC-LC → ADTS | Built-in AAC-LC → MPEG-TS | Retain initial paths after native validation. Profile, timestamp and container contracts must be explicit. |
| Ogg Vorbis | libvorbis → Ogg, chained links for metadata | Not implemented | Required Icecast output. Do not advertise Ogg/Vorbis as standard compatible Apple HLS. |
| Opus/FLAC | Additional existing output formats | Not implemented here | Preserve in parity inventory; the brief's minimum codec list does not authorize removal. |

[RFC 8216](https://www.rfc-editor.org/rfc/rfc8216) describes supported segment families and packed audio; [Apple's authoring specification](https://developer.apple.com/streaming/hls-authoring-specification-for-apple-devices.html) defines its codec/container and client requirements. Codec support and delivery support are separate promises. Ogg/Vorbis is not an entry in that Apple compatibility matrix. Browser/player coverage still requires actual sustained playback tests.

Native FFmpeg encoder availability, build options and licenses remain a blocking qualification item because FFmpeg is absent from the build jail. Native packaging must pin the chosen build and include its package options and transitive codec licenses. Neither Rust compilation nor the Windows FFmpeg build establishes this.

## PostgreSQL migration scope

Use the existing application/Doctrine model as the initial candidate. A database spike should establish portability before deciding to replace application services.

| Area | Concrete evidence and migration work |
|---|---|
| Connection/platform | [services.php](../../backend/config/services.php), lines 74–104, fixes `pdo_mysql`, charset/collation, MySQL driver flags and a custom MariaDB platform. Lines 153–154 register MySQL RAND/FIELD DQL functions. Replace platform configuration and query functions deliberately. |
| Schema history | `backend/src/Entity/Migration` contains 242 files; a targeted search for MySQL DDL patterns matches 133 files. This is a search count, not 133 individually assessed conversion tasks. Create a verified PostgreSQL baseline plus explicit legacy import tooling rather than assuming historic SQL can replay unchanged. |
| Types and comparisons | [MariaDbPlatform.php](../../backend/src/Doctrine/Platform/MariaDbPlatform.php) customizes high-precision datetime declarations/schema introspection. Review timestamp timezone interpretation, booleans, JSON/nulls, decimal precision, binary/text encodings, unsigned ranges and case-insensitive uniqueness/collations. |
| Selection queries | [StationPlaylistMediaRepository.php](../../backend/src/Entity/Repository/StationPlaylistMediaRepository.php) uses `ORDER BY RAND()`; registered FIELD and any callers require portability review. Compare queue selection and randomness behavior, not only successful parsing. |
| Bulk ingestion | [ListenerRepository.php](../../backend/src/Entity/Repository/ListenerRepository.php), line 208, uses `LOAD DATA LOCAL INFILE ... IGNORE`; [RunAnalyticsTask.php](../../backend/src/Sync/Task/RunAnalyticsTask.php), line 151, uses `... REPLACE`. Design COPY-to-staging plus explicit conflict handling/constraints. `REPLACE` and PostgreSQL upsert are not automatically identical. |
| Backup/restore | [AbstractDatabaseCommand.php](../../backend/src/Console/Command/AbstractDatabaseCommand.php) invokes mariadb-dump/mariadb and toggles FOREIGN_KEY_CHECKS; [OptimizeTablesCommand.php](../../backend/src/Console/Command/Debug/OptimizeTablesCommand.php) issues OPTIMIZE TABLE. Replace with PostgreSQL tools and maintenance procedures. |
| Provisioning | Environment defaults, DB setup/waits, installed PHP extension, both jail topologies and installation/update docs assume MariaDB. Replace alongside application tests; renaming MYSQL variables alone is insufficient. |

Rehearsal sequence: inventory the actual source schema/version and dataset; take a consistent copy; export with explicit encodings and time interpretation; import in dependency order into a PostgreSQL baseline; preserve identifiers and reset sequences; verify row counts, foreign keys, uniqueness, representative JSON/timestamps and media references; exercise logins, stations, requests, schedules, listener ingestion, analytics, backup and restore. Test pathological case collisions and NULL behavior before imposing constraints.

Cutover must define the write-freeze/consistency boundary and a validated recovery snapshot. Rollback includes restoring data and application versions together; a binary downgrade cannot undo new writes or incompatible schema changes. Production data was not accessed or migrated during this audit.

## Retain refactor replace and defer matrix

| Component | Action | Evidence and validation | Migration risk |
|---|---|---|---|
| PHP/Vue UI, entities and station workflows | Retain | Existing breadth and control adapter; test representative workflows on PostgreSQL. | High data/parity risk, avoid simultaneous UI rewrite. |
| Symphonia and Rubato | Retain provisionally | Native build passes; actual wrapper packetization defect reproduced. Fix state/buffer contracts and corpus tests. | High audio risk, not evidence that the libraries need replacement. |
| `DecodedTrack` whole-file production path | Replace incrementally | Duration-sized ownership established; keep as reference for finite offline fixtures. | High; cue/loudness/crossfade rely on random access. |
| `StreamResampler` wrapper | Replace | Reproduced frame-count mismatch. | High correctness priority. |
| Crossfade/gain/parser math | Retain and refactor storage | Existing unit tests; move to bounded windows, verify reference PCM and counts. | Medium/high around track marks and clipping. |
| `StreamClock` | Refactor | Monotonic counter already exists; add bounded lateness policy, actual-write accounting and soak tests. | High audible continuity risk. |
| Pipeline orchestration and control polling | Refactor | Disabled-harbor exit, delayed skip and callback stall reproduced. | High; use small behavior-preserving steps. |
| Harbor protocol/decoder | Refactor | Authentication integration useful; bound ingress/admission, correct resampling and correlate sessions. | High live compatibility risk. |
| FFmpeg subprocess encoding/muxing | Retain initially | Established native dependency candidate; no target FFmpeg runtime evidence yet. | Medium, codec/package variability. |
| PCM broadcast fan-out | Retain initially, specify bounds | Already bounded and nonblocking to producer; prove isolation with fault injection. | Medium. |
| Encoder duplication | Refactor after sink qualification | Add registry/encoded fan-out only for identical contracts. Benchmark before/after. | High lifecycle/header/metadata risk. |
| HLS module | Refactor | Existing path and smoke tests useful; generation-safe publication, disk caps, continuity and validators missing. | High restart/client risk. |
| MariaDB platform/schema/tools | Replace persistence implementation | Concrete driver, SQL, migration and tooling dependencies above. | Very high; copied-data rehearsal required. |
| FreeBSD integrated scaffold | Retain as starting point, refactor | It already installs local Icecast but still uses MariaDB. | High installation/upgrade risk. |
| Distributed MariaDB deployment as default | Replace for successor | Does not satisfy PostgreSQL/self-contained-jail target. Preserve legacy docs separately for existing installations. | High operational transition risk. |
| Existing rc.d and supervisor controls | Refactor | Existing service order is useful; permissions, readiness, shutdown and authority need explicit ownership. | Medium/high. |
| New general scripting engine or UI framework | Defer selection | Neither is fixed by the brief; first recover actual custom-config use cases. | Avoidable scope growth; parity decision remains necessary. |
| Performance claims and production cutover | Defer qualification | No controlled release workload or real listener matrix run. | Cannot declare capacity/readiness from current tests. |

## Proposed successor structure and deployment

The following is a direction for ADRs, not an approved replacement architecture or fixed buffer budget:

```text
PHP control and PostgreSQL
    bounded commands and frame-targeted events
                   |
media resolver and analysis workers --> bounded prepared audio blocks
live ingress and resampler -----------> bounded live audio blocks
                   |
          station render state machine
          monotonic frame timeline
          cue gain crossfade processing
                   |
          bounded PCM fan-out
                   |
        compatible encoder instances
                   |
       independent bounded muxers and sinks
          Icecast             HLS --> nginx
```

Retain one station process initially. Separate render responsibility from database/HTTP/scripts through bounded ownership transfer. Typed messages should carry station/source/track/session IDs and intended frame positions. Queue caps must be expressed as frames, bytes and time; transitions and analysis caches need independent limits. State how overload is rejected before choosing an implementation language for scripts. Arbitrary custom Liquidsoap source cannot simply execute in the successor without its prohibited runtime; its use cases need explicit migration.

The self-contained jail should contain web/control, PostgreSQL, local Icecast, engine processes, HLS serving and required background services. Separate Unix users/processes, local sockets and per-station filesystem permissions remain necessary inside that jail. Persist database/media/configuration separately from replaceable application releases. Use rc.d for top-level startup; if supervisord remains for dynamic station processes, it should own those children exclusively. Do not also enable an independent Icecast supervisor for the same process.

Package signed/pinned release inputs using a FreeBSD pkg/port workflow, built outside the runtime jail. [build-engine.sh](../../freebsd/webapp/build-engine.sh) currently runs `cargo build --release` without `--locked` and overwrites the installed binary from a mutable deployed checkout. Replace that deployment process with a versioned package, dependency/codec manifest, staged validation and atomic release selection. Keep lockfiles, toolchain/ports inputs and package artifacts; archive/vendor dependencies if offline rebuilds are required. No need for Docker, Linuxulator or a GitHub push to compile.

## Prioritized path forward

| Stage | Concrete work | Exit evidence |
|---|---|---|
| 0 Immediate baseline repairs | Fix optional-task lifecycle and failure exit codes; fix resampler accounting; service control at emission boundaries; remove feedback waits from rendering. Capture current behavior before each fix. | Native process regression tests, packetization/reference tests, measured skip/live event latency, stalled-callback continuity. |
| 1 Finish audit gate and contracts | Inventory actual station settings/custom behaviors, corpus and data; equip an isolated test jail with pinned FFmpeg/Icecast/PostgreSQL and explicit resource limits. Reconcile SPEC/README drift. | Current compatibility inventory, native codec manifest, reproducible corpus hashes, initial end-to-end/fault results and proposed budgets. |
| 2 Bounded single-station vertical slice | Stateful file decoder, bounded resampling/remixing, cue/gain, capped lookahead/tails/heads, deliberate underrun and late-audio handling, one MP3 Icecast output. Retain old path as comparison reference. | Same-fixture PCM correctness, stable memory versus media duration, listener decoding, clock/failure evidence. |
| 3 Live and scheduling parity | Bound live ingress; implement session ordering, handoffs, priority changes and schedule events; restore agreed recording/autocue/remote behaviors incrementally. | Live and schedule fixture suite including stalls, disconnects, DST and restart semantics. |
| 4 Delivery expansion | Sink progress deadlines/cancellation; MP3/AAC/Vorbis listener matrix; HLS publication/restart qualification; shared encoders with independent muxers/sinks. | Blocked sink cannot interrupt healthy outputs; validated HLS and metadata timing; sharing benchmark includes crashes and late subscribers. |
| 5 Application and PostgreSQL | Driver/platform/query changes, PostgreSQL baseline/import tooling, copied-data rehearsal, maintenance/backup replacement. This can start as a separate portability spike before stage 4 finishes. | Data invariants and application functional tests, backup/restore and rollback rehearsal. |
| 6 Package and qualify | Clean integrated jail install, service ordering/readiness, least privilege, upgrades/restore, controlled release workloads and soak. | Reproducible package inputs, clean-jail install/upgrade recovery and capacity evidence. |

Before stage 2, record ADRs for block/queue ownership, clock and stall policy, control completion/event ordering, analysis/loudness strategy, source/schedule compatibility, encoder sharing/muxing, PostgreSQL migration and service/package authority. Hardware scale, latency budgets, scripting model, supported FreeBSD releases and release policy remain open. No calendar estimate is defensible until the data and feature-parity spikes are complete; the largest uncertainty is application migration and compatibility, not Rust syntax.

## Benchmark and qualification plan

The supplied probes are a small reproducible diagnostic harness. They are not the complete performance harness required for the brief's audit gate. Build that harness before accepting optimization claims.

Use fixed corpus hashes covering MP3, AAC/MP4/ADTS, Vorbis, FLAC and WAV; mono/stereo/multichannel, several sample rates, short/truncated/corrupt media, cue boundaries, silence and peaks. For streaming conversion, compare concatenated output across chunk sizes with a reference after applying the documented delay/flush convention. Include deterministic clock tests and long native soaks.

Run release builds with fixed station/output configurations: one station; multiple stations; identical versus different encoder profiles; Icecast plus HLS; live switching; long files/streams; and a sink deliberately stopped from reading. Add separate kills of encoders/transports, stalled callbacks/children, unavailable storage, disk pressure and log pressure. Verify correct output before comparing speed.

Preserve exact commands, source/tool/package hashes, configuration, warm-up, sample duration, repeat count, cache state and raw observations. Collect parent plus child CPU/RSS and peaks, jail-wide memory, frame lateness/jitter/drift, queue high-water marks, underruns, callback latency, sink lag/reconnect counts, HLS freshness, disk/network usage and failure counts. Use a fixed CSV/JSON schema with run ID, monotonic timestamp, station/output ID, metric, value and unit. Report distributions and maxima, not only averages or decode throughput.

Set numerical acceptance budgets after measuring the representative hardware and station mix. Required invariants can already be stated: no duration-proportional retained PCM; no unbounded queue; control/callback work cannot stall render; a blocked sink cannot interrupt healthy sinks; advertised streams decode; playlist references remain valid; copied-data migration/restore preserves required records. Numerical tolerances and capacity are still proposals to establish.

## Reproducing this audit and remaining limits

From the repository root on Windows:

```powershell
Push-Location engine
cargo build --locked
cargo test --locked -- --nocapture
Pop-Location
python audit/2026-12-03/reproduce.py engine/target/debug/azuracast-engine.exe
./audit/2026-12-03/run-resampler-probe.ps1
```

The Python probes create deterministic temporary WAV media and mock callbacks, bind loopback only, and launch a separate diagnostic engine with no station network outputs. Runtime JSON includes binary and fixture SHA-256 values. The resampler probe includes the repository's actual decode module and links the already-built locked dependencies. The PowerShell helper discovers the current Cargo artifact directories rather than assuming a particular target layout. Temporary compiler artifacts are kept outside the repository.

Native build/test commands used the existing verified source mapping and serialized check → build → test. To reproduce the isolated native disabled-harbor check with Windows newline normalization:

```powershell
Get-Content -Raw audit/2026-12-03/disabled-harbor-freebsd.sh |
    ssh -o BatchMode=yes bsdbuild 'tr -d "\r" | sh'
```

The audit gate remains incomplete for production design selection: target FFmpeg/Icecast listener and HLS validation, copied-data PostgreSQL rehearsal, complete user-feature inventory, bounded-memory/fault-injection benchmarks, clean-jail installation and native soaks remain outstanding. Skip/callback/resampler diagnostic results are Windows results; the disabled-harbor termination was additionally reproduced natively. No reported test pass should be read as completing those missing checks.

The next implementation change should address the lifecycle/resampler/control defects in small patches with native regressions, followed by the bounded audio vertical slice. Keep PostgreSQL portability and parity discovery visible as first-class work rather than postponing them until an engine rewrite is finished.
