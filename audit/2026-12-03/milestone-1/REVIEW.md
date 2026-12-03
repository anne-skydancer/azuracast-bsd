# Milestone 1 Phase Zero implementation review

**Date:** 3 December 2026  
**Authoritative tree:** `bsdbuild:/repos/azuracast-bsd`  
**Branch:** `milestone1/phase-zero`  
**Baseline revision:** `28e163ab035e4c41afcc371c2b29775ad760d02a`  
**Final implementation revision:** `c1b47855ba91adc239c321716fdc0f46255460c7`  
**Status:** Phase Zero repairs implemented and native engine regressions passed, with the qualification gaps below. This is a milestone review, not production release approval.

## Result

The existing engine now remains active with live input disabled, reports configured listener failures as failures, resamples arbitrary PCM packetization consistently, services controls during track bodies and metadata during stalled live input, and keeps feedback HTTP completion off rendering. Superseded prefetch is retained across live takeover. Live ingress, request admission, callback payloads and command receipts have explicit bounds. Configuration rejects unsupported TLS/legacy relay intent rather than downgrading credentials to plaintext.

The native render pipeline, codecs and application have not been replaced. PHP/Vue and the existing per-station process model remain. No audio graph, Lua runtime, encoder-sharing architecture or database migration was introduced. No production service/database was modified and no Git repository was pushed.

## Authoritative baseline and preservation

[BASELINE.md](BASELINE.md) records the source mapping and procedure. All 1,781 initially dirty tracked files were compared against their HEAD blobs: every difference was CRLF versus LF, with zero substantive differences or mode-only changes. Untouched files retain their original bytes; there was no blanket reset or checkout cleanup. Existing `.vscode/` files remain outside these commits.

Local audit documents were reconciled into the previously absent native audit directory after an rsync dry run showing additions only. The amended brief and Decision Memorandum 3 are preserved here. Imported audit file modes were subsequently corrected from Windows-derived executable modes to ordinary document modes. Build output and Python bytecode are excluded from source mirroring.

The implementation and every implementation commit were made in the BSD tree. Windows is the receiving source mirror. Before the final mirror operation, the changed-path list and existing Windows modifications must be checked and rsync previewed; unrelated files and build artifacts must not be copied or deleted.

Cargo.lock SHA-256 remains:

```text
702aafed6bc9504bcd22e12adfb35073462add183d2b265b143dae8d13efc032
```

## Commits and rationale

The complete hashes and chronological subjects are in [COMMITS.txt](COMMITS.txt). The review/evidence documentation commit follows the final implementation revision and does not change product behaviour.

| Commit | Change and rationale |
|---|---|
| `c90792201` | Establish the authoritative baseline and preserve audit/engineering documents. |
| `3de42f71a` | Separate disabled optional harbor from essential-task failures; return nonzero failure status, cancel output ownership and enable child kill-on-drop. |
| `52ddd9dfd` | Replace packet-by-packet partial resampling with bounded accumulation, exact input accounting, delay removal and end flushing. Update live format/reset handling. |
| `16d99aa64` | Check control state between ordinary emission blocks; retain superseded prefetch; add bounded command receipts and an authenticated status endpoint. Own child async tasks so cancellation does not detach them. |
| `485bcfef9` | Replace rendering's feedback HTTP await with a bounded ordered dispatcher, deduplication at admission, bounded retries and correlated event IDs. |
| `87d68c8fa` | Bound harbor headers, connections, live queues, callback responses, API bodies and request admission; reserve live sessions atomically; preserve transport intent; tighten configuration and supervisor defaults; remove payload-value logging. |
| `e122edf38` | Move file preparation to blocking workers, cap optional external-processor waits, rebase overdue emission and commit frame accounting after PCM publication. Add real WAV and child-cleanup regressions. |
| `635748b08` | Add `--locked` to the native installation build command. |
| `e51cfbc2a` | Format touched Rust sources, add qualification procedures/results, and record explicit FFmpeg/PHP qualification limits. |
| `f5f944117` | Correct metadata starvation during stalled live input; allow live readiness to preempt an ordinary media-resolution wait while retaining its prefetch. |
| `c1b47855b` | Apply the same bounded live-message geometry to decoder flushes and normal output. |

## Files changed

[FILES.txt](FILES.txt) lists changes through the final implementation revision, including imported evidence. Product and regression changes are grouped below.

| Area | Files |
|---|---|
| Lifecycle and task ownership | [main.rs](../../../engine/src/main.rs), [task.rs](../../../engine/src/task.rs) |
| Decode and live ingress | [decode.rs](../../../engine/src/decode.rs), [harbor.rs](../../../engine/src/harbor.rs) |
| Control and preparation | [pipeline.rs](../../../engine/src/pipeline.rs), [control.rs](../../../engine/src/control.rs), [queue.rs](../../../engine/src/queue.rs), [autodj.rs](../../../engine/src/autodj.rs), [prepare.rs](../../../engine/src/prepare.rs) |
| Callback and validation boundaries | [feedback.rs](../../../engine/src/feedback.rs), [callbacks.rs](../../../engine/src/callbacks.rs), [server.rs](../../../engine/src/server.rs), [config.rs](../../../engine/src/config.rs) |
| Output lifecycle and optional processing | [output.rs](../../../engine/src/output.rs), [hls.rs](../../../engine/src/hls.rs), [audio_processing.rs](../../../engine/src/audio_processing.rs) |
| Native regression harness | [test_process.py](../../../engine/tests/test_process.py), [engine ignore rules](../../../engine/.gitignore) |
| PHP transport and log handling | [StreamEngine.php](../../../backend/src/Radio/Backend/StreamEngine.php), [AbstractCommand.php](../../../backend/src/Radio/Backend/Command/AbstractCommand.php), [EngineCallbackAction.php](../../../backend/src/Controller/Api/Internal/EngineCallbackAction.php) |
| FreeBSD installation defaults | [webapp supervisor](../../../freebsd/webapp/supervisord.conf), [Icecast supervisor template](../../../freebsd/icecast/supervisord.conf.tmpl), [build-engine.sh](../../../freebsd/webapp/build-engine.sh) |

## Before and after evidence

| Defect | Before correction | Native corrected result |
|---|---|---|
| Disabled harbor ends station | Process exited 0; configured harbor bind failure also exited 0. [Before](lifecycle-before.txt). | Disabled harbor stays active; SIGTERM exits 0; control/harbor bind failures exit nonzero. [After](lifecycle-after.txt). |
| Packet-dependent duration | 512-frame versus 2,048-frame packets produced different lengths. [Failing regression](resampler-before.txt). | Identical PCM output across packet sizes 1, 257, 512, 997, 1,024, 1,152, 2,048 and whole-input packetization. 49,152 frames at 48 kHz yield 45,158 frames at 44.1 kHz after the defined delay/flush convention. [After](resampler-after.txt). |
| Track-body control starvation | Skip and metadata regressions failed. [Before](control-before.txt). | Skip, metadata, live-readiness interruption and command-status tests pass. Prefetched Song 2 survives live takeover. [Final regressions](final-process-tests.txt). |
| Feedback blocks PCM | A two-second callback delay prevented the required PCM advance. [Before](callback-before.txt). | PCM advances while feedback waits; event ordering, deduplication and retry identity pass. Queue-exhaustion admission is unit-tested. [After](callback-after.txt), [final regressions](final-process-tests.txt). |
| Header read and handshake bounds | Oversized unbroken header and unfinished handshake timed out at the test client; invalid semantic configuration was accepted. [Before](security-before.txt). | Oversized headers close within the probe deadline, incomplete handshakes close, excess connections are rejected and unsafe configuration fails without secret echo. [After](security-after.txt). |
| Concurrent live admission | Both authenticated clients received HTTP 200. [Before](admission-before.txt). | Exactly one receives 200 and the other 403. [Final regressions](final-process-tests.txt). |
| Optional processor hangs renderer | Stalled stand-in prevented PCM advancement. [Before](processor-before.txt). | Deadline expiry bypasses the processor, kills/reaps the stand-in and leaves the engine running. Encoder shutdown is also tested with a stalled stand-in over IPv4 and IPv6. [Final regressions](final-process-tests.txt). |
| Metadata starves during live silence | A connected source with no next packet prevented metadata application. [Before](stalled-live-before.txt). | Metadata is handled while the engine waits for live data. [After](stalled-live-after.txt). |

The direct Rubato batch API is the numerical reference for wrapper equivalence. Real mono WAV fixtures at 32, 44.1 and 48 kHz, including truncated valid prefixes, additionally verify native file-decoder output frame counts. This does not constitute a complete independent perceptual or spectral quality assessment.

The last debug-build process run observed approximately **100.69 ms** from skip submission to native application logging and **100.64 ms** from metadata submission to callback observation. These are individual isolated fixture observations, not production percentiles, listener playback latencies or promised service levels. Tests allow explicit fixture deadlines; the ordinary emission block remains approximately 100 ms.

## Native build and regression results

[qualify.sh](qualify.sh) serializes the procedure and preserves failure exit codes. The final implementation revision passed:

| Evidence class | Result |
|---|---|
| `cargo check --locked` | Passed. [Log](final-check.txt). |
| `cargo build --locked` | Passed. [Log](final-build.txt). |
| Rust tests | **108 passed, zero failed, two explicitly ignored.** [Log](final-unit-tests.txt). |
| Native process regressions | **22 passed**, including IPv4/IPv6 encoder-connection cleanup stand-ins, bounded ingress, concurrency, callback isolation, live control and real WAV decoding. [Log](final-process-tests.txt). |
| Installation shell syntax | `sh -n freebsd/webapp/build-engine.sh` passed. The installation script itself was not executed. |
| Actual broadcast qualification | Not performed. No real Icecast server, encoded listener playback or HLS client was exercised. |

[final-environment.txt](final-environment.txt) records the jail-visible OS, CPU/memory and Python version. [final-dependencies.txt](final-dependencies.txt) records the unchanged lock hash and Rust/Cargo 1.98.1. No crate, native package or database dependency was added or upgraded. Python 3.12 was already installed under its versioned executable name; its standard library supplies the process harness.

The original test suite counted early-return FFmpeg tests as passing when FFmpeg was absent. These tests are now explicitly ignored by default and fail when explicitly requested without their dependency. They can be run with `cargo test --locked -- --ignored --nocapture` after provisioning a qualified native FFmpeg build.

**Skipped:** two native FFmpeg integration tests, because FFmpeg is unavailable.  
**Unqualified:** PHP lint/runtime, PHP application workflows and deployment integration, because PHP is unavailable. The PHP log/configuration corrections received source review only.  
**Unqualified:** actual codec/listener/HLS operation, release-mode capacity, long soaks and the complete malformed/reset/media corpus. [Qualification limits](final-qualification-limits.txt).

## Explicit operational policies and compatibility implications

These are Phase Zero safety limits and recovery choices, not measured capacity targets or final successor defaults:

- Live admission allows eight concurrent connection handlers and one reserved session. Header input is capped at 8 KiB with a five-second header deadline. Existing authentication timeout remains five seconds. djon completes before djoff is attempted; a session stays reserved through teardown.
- Decoded live ingress has 64 messages, each at most 4,410 stereo frames. The queued PCM maximum is 2,257,920 bytes, approximately 6.4 seconds, excluding decoder state, the current packet, in-flight processing and process overhead. Producer backpressure runs outside the renderer. The old configurable live-buffer fields are validated but still do not determine the queue depth.
- Each request queue admits at most 256 URIs of at most 4 KiB. Metadata overrides admit the six already-consumed metadata keys, at most 1 KiB per value. HTTP bodies are capped at 16 KiB. New excess/invalid requests fail explicitly rather than accumulating indefinitely.
- Command receipts retain at most 256 records. Skip/metadata responses preserve `ok` and add `accepted` and `request_id`; authenticated `GET /commands/{id}` reports accepted/applied or expired/unknown. Applied means native control consumption, not listener confirmation. Existing coalescing behaviour is retained.
- Feedback has one ordered worker, 64 queued events and at most 16 KiB per admitted payload. Each event gets up to three attempts with bounded waits and the existing per-call timeout. Overflow and exhausted retries log explicit reconciliation errors. Event IDs remain the same across retries. The queue is in memory; process cancellation cancels its worker.
- Callback bodies are capped at 64 KiB, redirects are disabled and response bodies are not echoed into parse-error logs. Album-art reads are capped while receiving, not only after allocation.
- Config input is capped at 256 KiB. Validation checks station/key identities, bind addresses, callback URL authority/options, finite/ranged fades/loudness, output counts, mount/header safety, HLS paths/names/windows and codec settings. Current limits include 30-second fades, 64 total configured outputs and bounded HLS windows. FLAC's ignored bitrate is not treated as a meaningful rate-control setting.
- TLS and legacy relay intent is preserved by PHP generation and rejected by the current engine when unsupported. HTTPS or SHOUTcast transport has not been implemented here; rejection replaces unsafe plaintext attempts. This can prevent previously misleading configurations from starting and needs native PHP/application qualification before deployment.
- An optional external processor is bypassed after a 250 ms deadline. Clock lateness beyond 250 ms causes a reported execution-time rebase while retaining audio, rather than an unbounded catch-up burst. Frame submission is committed after processing/publication. No hard real-time guarantee is implied.
- Supervisor socket defaults change from 0666 to 0660. Existing installed sockets were not modified. Operators must apply and qualify the new defaults during a separately authorized deployment.

Codec independence remains intact: PCM processing does not depend on MP3 output. MP3, Vorbis, AAC-LC, HE-AAC, Opus and FLAC remain in the successor compatibility scope. Existing encoder/muxer architecture remains; HE-AAC, TLS/SHOUTcast and complete receiving-client coverage remain qualification/implementation gaps, not silently removed capabilities.

## Remaining defects and limitations

1. Production file playback still retains whole tracks. Bounded streaming file decode, bounded transition storage and whole-system resource budgets belong to the approved vertical-slice investigation and are not implemented here.
2. Feedback is best effort across bounded retries, not a durable outbox. Played-history and DJ-session events need an explicit persistence/reconciliation contract before stronger crash/outage guarantees can be claimed. Durable request reservation across restarts is also not established by the within-process prefetch fix.
3. Native tests exercise control application and PCM files, not listener-visible timing through real encoders, sockets and players. Full metadata frame alignment and exact transition semantics require further integration fixtures.
4. Live clock drift compensation, chained-media resets/rate changes in a representative codec corpus and full channel-layout correctness remain unqualified. The simple existing multichannel downmix is retained.
5. Output write-progress deadlines, reconnect policies, HLS generation-safe restarts and independent multi-codec correctness remain subsequent delivery work. Kill-on-drop and owned-task cancellation do not replace that qualification.
6. PHP security/configuration changes, supervisor permission rollout, last-valid application configuration recovery and station filesystem isolation need the native application/service environment.
7. Complete feature parity, recording, remote source execution and custom policy migration remain visible in the earlier compatibility inventory. This milestone does not claim an integral Liquidsoap replacement is already complete.

## Feasibility work and next milestone

No Lua, PostgreSQL or replacement-audio-graph prototype is presented as completed. Their approval remains in effect, but this implementation stops at the requested Phase Zero review.

The recommended next milestone is independently reviewable native feasibility work: provision an isolated codec/application test environment; finish the versioned compatibility matrix; demonstrate restricted Lua/process isolation; demonstrate bounded codec-independent audio execution with one MP3 Icecast listener path; and rehearse PostgreSQL portability on copied data. Keep these investigations separate from production deployment and from each other. Establish independent multi-codec correctness and transport isolation before encoder sharing.

The production pipeline must not undergo irreversible architectural replacement until that evidence and its decision records have been reviewed.
