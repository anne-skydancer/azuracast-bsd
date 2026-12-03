# AzuraCast BSD Successor
## Technical, Architectural and Engineering Implementation Brief

**Date:** 3 December 2026  
**Target platform:** Native FreeBSD amd64  
**Primary engine language:** Rust  
**Application layer:** Existing PHP/Vue architecture  
**Target database:** PostgreSQL  
**Preferred embedded programming language:** Lua 5.4  
**Reference document:** AUDIT.md  
**Audited baseline:** `28e163ab035e4c41afcc371c2b29775ad760d02a`

---

# 1. Mission and fundamental requirements

Evolve the existing AzuraCast BSD repository into a reliable, computationally efficient, fully native FreeBSD broadcasting platform.

The successor must provide an integral replacement for Liquidsoap, encompassing the audio execution engine, programmable source composition, scheduling, processing, encoding and delivery capabilities upon which AzuraCast depends.

Liquidsoap is unavailable through the standard FreeBSD package ecosystem. Its replacement is therefore a fundamental project requirement, not an optional modernization exercise.

The production system must operate without dependencies on:

- Liquidsoap.
- OCaml.
- OPAM.
- Docker.
- Linux emulation or Linuxulator.
- Proprietary audio processing software.

The complete system must be buildable, testable, packageable, deployable and maintainable natively on FreeBSD.

This project is not an indiscriminate rewrite of AzuraCast.

Preserve functioning application behavior, validated mathematical algorithms, established station workflows and useful existing infrastructure. Replace architectural components where demonstrated correctness, reliability, resource consumption or performance problems justify doing so.

The system must be designed as a continuous broadcasting engine rather than a conventional media player.

## 1.1 Engineering priorities

In descending order:

1. Broadcast continuity and operational reliability.
2. Mathematical correctness of audio processing.
3. Bounded and predictable resource consumption.
4. Fault isolation and recoverability.
5. Functional compatibility with AzuraCast.
6. Computational efficiency.
7. Extensibility and maintainability.

Security is a cross-cutting requirement applying to every subsystem.

Performance improvements must not compromise audio correctness, security or broadcast continuity.

---

# 2. Development methodology

Proceed incrementally, addressing one coherent subsystem at a time.

Before modifying a subsystem:

- Inspect its actual implementation and dependencies.
- Establish its observable behavior.
- Identify ownership, allocation, concurrency and failure boundaries.
- Create reproducible regression tests.
- Document the intended replacement or correction.
- Preserve a working reference implementation where useful.

Do not undertake speculative optimization without measurements.

Do not introduce unnecessary dependencies, frameworks or abstraction layers.

Do not silently remove existing functionality because it is absent from the current implementation or difficult to migrate.

Use the existing native FreeBSD build environment through `bsdbuild`.

Native compilation and testing are mandatory qualification steps. Windows testing is supplemental.

Use locked dependency builds.

Do not synchronize, overwrite, reset or clean the existing remote checkout without inspecting its state and obtaining authorization where necessary.

Do not deploy to production stations or modify production databases.

Do not push repository changes without explicit authorization.

Treat the supplied AUDIT.md as the initial engineering baseline. Verify its findings against the current repository before implementing corrections.

Distinguish clearly between:

- Reproduced defects.
- Source-derived findings.
- Mathematical calculations.
- Measured performance.
- Architectural hypotheses.
- Unverified assumptions.

---

# 3. Phase Zero: Immediate correctness and security repairs

Address the demonstrated defects identified in AUDIT.md through small, independently testable patches.

These repairs must proceed independently of the longer-term architectural investigation.

## 3.1 Engine lifecycle

Correct the behavior whereby disabling the harbor live-input subsystem causes the entire station engine to terminate successfully.

Distinguish between:

- Disabled optional components.
- Requested shutdown.
- Recoverable subsystem failures.
- Essential subsystem failures.

Essential failures must produce appropriate diagnostics and exit status.

Implement process-level regression tests on native FreeBSD.

Verify coordinated cancellation, child-process termination and resource cleanup.

## 3.2 Resampler correctness

Replace the defective `StreamResampler` wrapper.

Retain Rubato provisionally. The audit demonstrates incorrect wrapper behavior, not an inherent defect in Rubato.

The replacement must:

- Accept arbitrary input packet sizes.
- Accumulate incomplete input blocks.
- Consume all valid input samples exactly once.
- Preserve resampler state between calls.
- Handle decoder resets.
- Handle sample-rate changes.
- Implement explicit end-of-stream flushing.
- Account for filter delay.
- Avoid duration-proportional allocations.

The concatenated output must be invariant, within documented numerical tolerances, under different packetization of identical source PCM.

The expected output frame count must follow the rational relationship:

N_out = N_in × f_out / f_in

Any deviation must be attributable to explicitly documented filter delay, rounding and flushing semantics.

Reproduce and correct the audit's observed discrepancy:

| Input packet size | Observed output frames |
|---|---:|
| 512 frames | 90,197 |
| 1,024 frames | 45,039 |
| 2,048 frames | 22,459 |

All three cases contain 49,152 input frames at 48 kHz, converted to 44.1 kHz. The nominal output is approximately 45,158 frames before delay and flushing adjustments.

Test regular and irregular packet sizes, short streams, multichannel input, truncated input and sample-rate conversions.

Validate against a trusted reference implementation.

## 3.3 Control responsiveness

Remove track-body control starvation.

Skip requests, live takeover, disconnects, metadata changes and priority events must be processed at bounded audio emission boundaries.

Distinguish command acceptance from command application.

Introduce correlated request identifiers and frame-positioned events where appropriate.

Prevent prefetched or abandoned tracks from silently consuming queued requests.

Preserve the intended station priority semantics until a revised contract has been explicitly approved.

## 3.4 Callback isolation

Remove synchronous dependency on HTTP callback completion from the audio rendering path.

Implement bounded asynchronous callback handling with explicit:

- Ordering.
- Deduplication.
- Retry policy.
- Cancellation.
- Timeout.
- Event identity.
- Overflow behavior.

A stalled callback must not stop audio delivery.

Determine which events require durable delivery and which can safely be superseded.

Do not introduce unbounded background tasks as a substitute for synchronous blocking.

## 3.5 Immediate security corrections

Investigate and correct:

- World-writable supervisor control sockets.
- Password-bearing callback payloads in logs.
- Unbounded harbor header reads.
- Missing handshake deadlines.
- Missing connection admission limits.
- Concurrent live-session admission races.
- Missing semantic configuration validation.
- Unbounded callback response bodies.
- Unsafe handling of credentials intended for TLS connections.

Do not postpone demonstrated security defects until the final packaging phase.

---

# 4. Integral Liquidsoap replacement

## 4.1 Scope

The successor must implement the complete set of Liquidsoap capabilities required by AzuraCast.

It must not merely replace Liquidsoap's decoder, AutoDJ functionality or output encoder.

Liquidsoap is fundamentally a programmable stream-processing system. Its replacement must therefore encompass both the native execution machinery and the programmable orchestration environment.

The proposed architecture consists of:

- A native Rust audio execution engine.
- A typed, validated audio source and processing graph.
- An embedded Lua 5.4 programming environment.
- Existing AzuraCast PHP/Vue management functionality.
- PostgreSQL persistence.
- Native FreeBSD service and packaging infrastructure.

Lua is the preferred programming environment, subject to native feasibility and security qualification.

Rust remains responsible for all time-critical audio execution.

## 4.2 Contemporary Liquidsoap investigation

Use the contemporary Liquidsoap implementation and its AzuraCast integration as architectural and behavioral references.

The audit identifies Liquidsoap v2.4.6 and pins the inspected upstream source to:

`f46fec438704476364db20e9fdff00553eb06e81`

The inspected upstream AzuraCast source is pinned to:

`96822cbea62c5e51c46181c107aa099c30a7f72e`

Verify the relevance of these baselines before expanding the investigation.

Study:

- Frame representation.
- Clock implementation.
- Source readiness.
- Dynamic request resolution.
- Source graph composition.
- Harbor input.
- Bounded buffering.
- Track-sensitive switching.
- Crossfade operators.
- Shared encoding.
- Output connection management.
- Metadata propagation.
- Failure and recovery semantics.

Do not mechanically translate the OCaml implementation into Rust.

Preserve source provenance and review licensing obligations before incorporating any upstream implementation code.

## 4.3 Functional equivalence matrix

Produce a comprehensive functional equivalence matrix covering at least:

| Capability | Proposed ownership |
|---|---|
| Programmable station definitions | Lua |
| Source graph construction | Lua and Rust |
| Source graph validation | Rust |
| Source graph execution | Rust |
| Audio clock management | Rust |
| File decoding | Rust / Symphonia |
| Resampling | Rust / Rubato |
| Live DJ input | Rust |
| Live DJ authentication | Rust and PHP |
| Dynamic requests | Rust and PHP |
| Source selection policies | Lua and Rust |
| Scheduled switching | PHP, Lua and Rust |
| Fallback chains | Rust with Lua declarations |
| Crossfading and mixing | Rust |
| Cue detection and autocue | Rust |
| Loudness normalization | Rust |
| Audio filters and effects | Native DSP |
| Metadata manipulation | Rust and Lua |
| Track boundary propagation | Rust |
| Encoding and encoder sharing | Rust-managed codecs |
| Icecast source connections | Rust |
| HLS generation | Rust-managed muxing |
| Live broadcast recording | Rust |
| Remote stream ingestion | Rust |
| Runtime configuration | Lua and typed Rust configuration |
| External control interface | Rust HTTP API |
| Error recovery | Rust |

These ownership assignments are architectural proposals and must be validated.

Classify every capability as:

- Implemented.
- Partially implemented.
- Defective.
- Missing.
- Requiring an explicit compatibility decision.

Missing functionality must not be silently excluded from the successor.

Functional equivalence with AzuraCast is mandatory.

Source-level compatibility with arbitrary Liquidsoap scripts is not automatically required. However, the capabilities represented by those scripts must be inventoried and given an explicit migration path.

---

# 5. Native programmable audio graph

Investigate a typed Rust audio execution graph as a first-class architectural candidate.

The graph should support:

- Source nodes.
- Transformation nodes.
- Selection and switching nodes.
- Fallback nodes.
- Mixing nodes.
- Transition nodes.
- DSP nodes.
- Encoding nodes.
- Output nodes.
- Recording nodes.

The conceptual execution model is:

```text
Lua station definition
          |
Rust graph compiler and validator
          |
Native audio execution graph
          |
  +-------+--------+--------+
  |       |        |        |
AutoDJ Requests  Live DJ  Remote
  |       |        |        |
  +-------+--------+--------+
          |
Priority / switching / fallback
          |
Transitions / mixing / DSP
          |
Compatible shared encoders
          |
  +-------+--------+
  |                |
Icecast           HLS
```

Lua constructs and configures the graph. Rust validates and executes it.

The graph must continue operating independently of the Lua interpreter.

## 5.1 Graph contracts

Define:

- Node lifecycle.
- Source readiness and availability.
- Audio block ownership.
- Graph validation.
- Cycle detection.
- Clock-domain boundaries.
- Bounded buffering.
- Backpressure and overflow policies.
- Frame-positioned metadata.
- Track boundary events.
- Source interruption semantics.
- Transition semantics.
- Fault propagation and isolation.
- Safe graph reconfiguration.
- Atomic activation of validated graph revisions.
- Recovery to the last-known-good configuration.

Investigate whether graph execution should be pull-based, push-based or hybrid.

Compare:

1. Static graph compilation.
2. Dynamic graph execution.
3. Hybrid execution with prevalidated native graph revisions.

Do not introduce general-purpose graph machinery where a simpler execution model demonstrably satisfies the compatibility requirements.

However, do not constrain the architecture to a fixed AutoDJ pipeline if doing so prevents integral Liquidsoap replacement.

## 5.2 Graph configuration

The architecture must accommodate both:

- Standard AzuraCast-generated station configurations.
- Advanced administrator-defined station configurations.

Standard stations must not require administrators to write custom scripts.

The application should be able to generate validated graph definitions from existing station settings.

Investigate whether a canonical typed graph representation can serve as the common interface for generated configuration and Lua-defined configuration.

---

# 6. Embedded Lua programming environment

## 6.1 Language selection

Investigate Lua 5.4 as the preferred integral configuration and orchestration environment, initially through the Rust `mlua` crate.

Compare against:

- QuickJS-based JavaScript embedding.
- Embedded Python.
- A purely declarative Rust configuration and event system.

Evaluate:

- Native FreeBSD compatibility.
- Embedding complexity.
- Runtime footprint.
- Startup overhead.
- Garbage collection.
- Execution isolation.
- Dependency footprint.
- Licensing.
- Maintainability.
- Security.
- Host API ergonomics.

Investigate statically embedding the Lua interpreter so that no separate Lua installation is required.

Standard Lua 5.4 is the preferred initial candidate. LuaJIT may be investigated later if measurements establish a compelling need.

## 6.2 Scripting responsibilities

The programming environment should support:

- Native source graph construction.
- Source selection.
- Playlist policies.
- Dynamic requests.
- Jingle insertion.
- Scheduled events.
- Live DJ takeover policies.
- Transition selection.
- Metadata transformation.
- Fallback behavior.
- Station-specific automation.
- Custom event handlers.
- Validated runtime graph manipulation.

Scripts express policy and intent.

Rust validates and executes those intentions.

## 6.3 Prohibited scripting responsibilities

Scripts must not directly own or execute:

- The audio render loop.
- Sample-level DSP.
- Audio clock management.
- Decoder internals.
- Encoder internals.
- Arbitrary operating-system commands.
- Unrestricted filesystem access.
- Unrestricted network access.
- Native library loading.

Do not expose unrestricted access to the operating system through Lua standard libraries or host callbacks.

## 6.4 Illustrative station API

Investigate a domain-specific Lua API resembling the following:

```lua
local autodj = source.autodj()
local requests = source.requests()
local live = source.harbor()
local emergency = source.file("fallback.mp3")

local radio = source.fallback({
    sources = {
        requests,
        live,
        autodj,
        emergency
    },
    track_sensitive = false
})

radio = audio.crossfade(radio, {
    duration = 3.0,
    mode = "smart"
})

radio = audio.normalize(radio, {
    target_lufs = -14
})

radio = audio.limit(radio, {
    peak_db = -1.0
})

local mp3 = encoder.mp3(radio, {
    bitrate = 128
})

output.icecast(mp3, {
    mount = "/radio.mp3"
})

output.hls(radio, {
    codec = "aac",
    bitrate = 128,
    segment_duration = 6
})
```

This is an illustrative proposed API, not an existing implementation or mandated syntax.

Numerical settings and source ordering are illustrative rather than approved production defaults.

Investigate event-driven station automation resembling:

```lua
station.on("hour_changed", function(event)
    queue.insert_jingle("station-ident")
end)

station.on("live_connected", function(event)
    transition.crossfade({
        duration = 2.5,
        curve = "equal_power"
    })

    source.select("live")
end)
```

Define the exact relationship between script events, validated commands and native frame-positioned execution.

## 6.5 Execution isolation

Script execution must occur outside the time-critical render path.

Investigate per-station scripting contexts, bounded event queues and restricted host APIs.

Implement or demonstrate enforceable:

- Memory limits.
- Instruction limits.
- Execution deadlines.
- Host-call restrictions.
- Error isolation.
- Script cancellation.
- Validated configuration reload.
- Last-known-good policy fallback.

An infinite loop, allocation storm or script error must not interrupt healthy audio rendering.

Evaluate whether untrusted scripts require a separate process rather than relying solely on in-process sandboxing.

Do not claim that instruction hooks or restricted standard libraries alone establish a complete security boundary.

---

# 7. Mathematical and computational audio model

Develop an architecture decision record describing the continuous audio model before implementing the replacement production pipeline.

## 7.1 Audio representation

Investigate fixed-capacity PCM blocks carrying:

- Sample rate.
- Channel layout.
- Valid frame count.
- Absolute station frame position.
- Source identity.
- Track identity.
- Track boundary markers.
- Frame-positioned metadata events.
- Discontinuity indicators.

Investigate interleaved versus planar representation based on measured decoder, resampler, DSP and encoder requirements.

Evaluate buffer reuse and allocation-free steady-state processing.

Do not assume that zero-copy operation is always achievable or beneficial.

## 7.2 Block geometry

Benchmark candidate block durations of approximately:

- 5 milliseconds.
- 10 milliseconds.
- 20 milliseconds.
- 40 milliseconds.
- 100 milliseconds.

These are experimental candidates, not mandated production values.

At 44.1 kHz, account for fractional frame counts where the selected duration does not correspond to an integer number of frames.

Evaluate:

- Control latency.
- Scheduling overhead.
- Cache locality.
- SIMD suitability.
- Allocation overhead.
- Encoder compatibility.
- DSP efficiency.
- Deadline misses.
- CPU consumption.

Determine whether processing block size, decoder packet size and encoder frame size should be independent.

## 7.3 Bounded memory

Replace production whole-track PCM retention with bounded streaming decoding.

For stereo float32 PCM at 44.1 kHz:

M(t) = 44,100 × 2 × 4 × t bytes

A five-minute track requires approximately 101 MiB of raw PCM storage.

Two simultaneously retained five-minute tracks require approximately 202 MiB before intermediate allocations.

A one-hour track requires approximately 1.18 GiB of raw PCM storage.

This memory model is unsuitable for a scalable continuous broadcasting engine.

Production retained PCM memory must not grow proportionally with media duration.

Provide independently bounded storage for:

- Decoder input.
- Resampling accumulation.
- Decode-ahead.
- Live ingress.
- Transition windows.
- DSP state.
- Encoder queues.
- Output transport queues.
- Pending commands.
- Pending callbacks.
- Pending script events.

Express limits in frames, bytes and time as appropriate.

Preserve the existing whole-file decoder as an offline reference until streaming equivalence has been established.

## 7.4 Audio clock

Retain the existing monotonic frame-counter foundation.

Investigate integer or rational deadline calculation to avoid cumulative timing error.

Distinguish:

- Rendered frames.
- Submitted frames.
- Encoder-consumed frames.
- Transport-written frames.

Do not equate transport-written frames with listener playback.

Define explicit underrun, overrun, discontinuity, lateness and recovery policies.

Prevent unbounded catch-up bursts following a stalled operation.

Civil scheduling time must remain separate from the monotonic audio timeline.

Investigate clock drift between live input, station rendering and downstream consumers.

Determine whether adaptive sample-rate conversion is required.

Investigate multiple clock domains where independent sources or outputs cannot share a single timing contract.

---

# 8. Render engine and concurrency architecture

Design the station renderer as a bounded state machine operating within the proposed native graph architecture.

The renderer must advance through audio blocks while servicing pending control events at defined boundaries.

Investigate three execution models:

1. Tokio-based rendering with isolated blocking workers.
2. A dedicated native render thread with asynchronous surrounding services.
3. A hybrid architecture with dedicated time-critical processing and Tokio-managed I/O.

The dedicated native render-thread model is the preferred initial hypothesis, not a predetermined benchmark conclusion.

Benchmark plausible approaches on native FreeBSD before selecting the final model.

## 8.1 Control plane and audio plane

Establish explicit separation between the control plane and audio plane.

The control plane manages:

- HTTP callbacks.
- Station control.
- Database interaction.
- Lua orchestration.
- Network management.
- Metadata services.
- Media resolution.
- Scheduling policy.

The audio plane manages:

- Native graph execution.
- Audio block processing.
- Clock advancement.
- Source transitions.
- DSP.
- Bounded PCM publication.

The audio plane must never wait for the control plane to complete an operation.

## 8.2 Render-path restrictions

The render path must not perform unbounded operations, including:

- Network requests.
- Database queries.
- Blocking filesystem access.
- External process waits.
- Script execution.
- Unbounded allocation.
- Unbounded lock acquisition.

Investigate preallocated buffers, bounded ownership transfer and appropriate queue structures.

Do not introduce unsafe lock-free implementations without demonstrating a need and establishing their correctness.

Investigate FreeBSD scheduling and timing facilities, but do not assume elevated real-time scheduling privileges are necessary or appropriate.

The objective is predictable soft real-time behavior.

## 8.3 Multicore and station scalability

Investigate efficient utilization of the available amd64 multicore hardware.

The initial development environment includes a Ryzen 7 9700X with 16 logical CPUs visible to the build jail.

Do not assume that all visible host resources are reserved for the broadcasting system.

Evaluate:

- Per-station render threads.
- Shared decoder worker pools.
- Independent encoding workers.
- Thread contention.
- Cache locality.
- CPU affinity where justified.
- SIMD acceleration.
- Context-switch overhead.
- Scaling across multiple stations.

Retain one station process initially unless measurements or security requirements justify a different isolation model.

Avoid creating a thread for every graph node without evidence that such a model is beneficial.

---

# 9. DSP and transitions

Retain existing validated DSP algorithms wherever appropriate.

Establish a documented processing order covering:

- Channel conversion.
- Resampling.
- Cue handling.
- ReplayGain.
- Loudness normalization.
- Crossfading.
- Mixing.
- Peak limiting.
- Final output conditioning.

Preserve current audible behavior unless an intentional change is approved.

Investigate EBU R128 and ITU-R BS.1770-compliant loudness measurement.

Whole-track integrated loudness may require an offline analysis pass or cached analysis results.

Do not silently substitute automatic gain control.

Investigate bounded transition windows that preserve existing smart crossfade behavior without retaining complete tracks.

Investigate:

- Equal-power transitions.
- Existing smart crossfade decisions.
- Silence detection.
- Cue accuracy.
- Peak preservation.
- Clipping prevention.
- True-peak limiting where appropriate.
- Autocue analysis and caching.
- Live-to-AutoDJ transitions.
- AutoDJ-to-live transitions.

Evaluate open-source replacements for proprietary audio processing capabilities.

Do not introduce mandatory proprietary dependencies.

Preserve mathematical reference implementations and establish numerical regression fixtures.

---

# 10. Encoding and delivery

Retain FFmpeg initially as the native codec and muxing implementation.

The audit's FreeBSD build jail did not contain FFmpeg. Two integration tests returned early and were counted as successful.

Native FFmpeg availability and behavior therefore remain unqualified.

Install and qualify the chosen FreeBSD FFmpeg build in an isolated test environment.

Verify actual encoder availability, package options and licensing.

Compare subprocess-based encoding with direct native library integration only after obtaining a reliable baseline.

Do not undertake custom codec development without demonstrating a compelling need.

## 10.1 Encoder sharing

Investigate a registry of compatible encoder instances.

Encoder sharing must consider the complete encoding contract, including:

- Codec and profile.
- Sample rate.
- Channel layout.
- Bitrate and rate-control mode.
- Frame geometry.
- Codec-specific options.
- Header and initialization requirements.
- Metadata lifecycle.
- Timeline semantics.
- Discontinuity semantics.

Share encoded packets only where compatibility is demonstrated.

Keep muxers, transport queues and reconnect state independent.

Investigate late subscriber initialization and codec-header availability.

A shared encoder failure must not propagate into unrelated encoding profiles.

## 10.2 Output fault isolation

Every output must have bounded queues, write-progress deadlines and cancellation behavior.

A stalled or disconnected output must not interrupt healthy outputs.

Implement explicit reconnect and stale-audio policies.

Investigate exponential backoff and jitter where appropriate.

Ensure all child processes are terminated and reaped during shutdown.

Preserve bounded diagnostic output from external encoders.

## 10.3 Delivery compatibility

Qualify:

- MP3 Icecast delivery.
- AAC Icecast delivery.
- Ogg Vorbis Icecast delivery.
- AAC-based HLS delivery.

Preserve existing Opus and FLAC capabilities in the compatibility inventory.

Treat codec support and transport compatibility as separate requirements.

Do not advertise Ogg Vorbis as standard Apple-compatible HLS.

Implement:

- Generation-safe HLS publication.
- Restart continuity.
- Explicit discontinuity semantics.
- Bounded disk usage.
- Reference-safe segment retention.
- Atomic publication where required.

Test actual listener decoding rather than merely verifying that an encoder produces bytes.

## 10.4 Remote sources and relays

Recover and qualify remote-stream ingestion and relay behavior.

Investigate:

- HTTP and HTTPS sources.
- Remote scheduled streams.
- Connection timeouts.
- Duration-enforced playback.
- TLS verification.
- Authentication.
- IPv4 and IPv6 compatibility.
- Reconnection.
- Remote source failure and fallback.

Never silently transmit credentials over plaintext when the configured transport requires TLS.

---

# 11. Scheduling, requests and metadata

Preserve existing AzuraCast station workflows and recover missing Liquidsoap-dependent behavior.

Define the relationship between:

- PHP civil-time scheduling.
- Lua station policy.
- Native monotonic audio timing.
- Dynamic request queues.
- Live DJ readiness.
- Prefetched media.
- Interrupting events.
- Frame-positioned metadata.

Investigate:

- Schedule edits during playback.
- Daylight-saving transitions.
- Missed scheduled events.
- Station restarts.
- Prefetch invalidation.
- Request reservation and requeue semantics.
- Manual AutoDJ operation.
- Jingle and fallback metadata behavior.
- Live session ordering.
- Live broadcast recording.

Do not allow prefetched media to make future scheduling decisions irreversible.

Attach metadata and track events to explicit audio frame positions.

Ensure delayed encoders and outputs receive metadata corresponding to their audio timeline.

---

# 12. PostgreSQL migration

Treat PostgreSQL migration as a parallel, first-class engineering workstream.

Retain the existing PHP/Vue application and Doctrine entity model wherever practical.

Audit and migrate:

- Database connection configuration.
- Doctrine platform extensions.
- MySQL-specific DQL functions.
- Native SQL queries.
- Schema migration history.
- Bulk ingestion.
- Timestamp semantics.
- JSON handling.
- Collation and uniqueness.
- Backup and restore tooling.
- Database maintenance.
- Provisioning and upgrades.

The audit identifies 242 historical migration files, of which 133 match targeted MySQL DDL search patterns. This establishes migration scope requiring investigation, not a definitive count of conversion tasks.

Create a verified PostgreSQL schema baseline and explicit legacy import tooling.

Do not assume MariaDB migration scripts can be replayed unchanged.

Investigate PostgreSQL-native alternatives for:

- `ORDER BY RAND()`.
- MySQL FIELD functions.
- `LOAD DATA LOCAL INFILE`.
- MySQL REPLACE semantics.
- MySQL-specific timestamp and collation behavior.

Validate migration using copied datasets, preserving:

- Identifiers.
- Relationships.
- Timestamps.
- Media references.
- JSON values.
- Required uniqueness constraints.
- Application-level semantics.

Reset sequences appropriately following imports.

Test application workflows, analytics, backup, restore and rollback.

Define the consistency and write-freeze boundaries required for eventual migration.

Do not modify production data.

---

# 13. Native FreeBSD packaging and deployment

The successor must operate natively inside a self-contained FreeBSD jail.

The deployment architecture should include:

- PHP application and web interface.
- PostgreSQL.
- Native Rust station engines.
- Integral Lua programming environment.
- Local Icecast.
- HLS delivery.
- Required background services.
- Persistent configuration and media storage.

Separate persistent data from replaceable application releases.

Use appropriate Unix service identities and least-privilege permissions.

Define clear service ownership between rc.d and any retained process supervisor.

Do not allow multiple service managers to independently supervise the same process.

Produce repeatable, versioned packages with pinned dependencies.

Investigate FreeBSD pkg and ports-based packaging.

Build packages outside the production runtime jail.

Support:

- Clean installation.
- Configuration validation.
- Service readiness.
- Coordinated shutdown.
- Upgrades.
- Rollback.
- Backup and restoration.
- Offline recovery.

Preserve toolchain versions, lockfiles, dependency manifests and package artifacts.

Do not require GitHub access or a mutable deployed source checkout for normal installation and operation.

---

# 14. Benchmarking and qualification

Establish a reproducible native benchmark harness.

Use release builds for performance qualification.

Record exact source revisions, dependency versions, package options, compiler settings, workload configuration and fixture hashes.

## 14.1 Audio correctness corpus

Create a reproducible corpus covering:

- MP3.
- AAC.
- MP4 audio.
- ADTS.
- Ogg Vorbis.
- FLAC.
- WAV.
- Mono.
- Stereo.
- Multichannel audio.
- Multiple sample rates.
- Very short files.
- Extended recordings.
- Truncated media.
- Corrupt media.
- Silence.
- Peaks.
- Cue boundaries.
- Decoder resets.

Compare streaming output against reference PCM with explicitly documented numerical tolerances.

## 14.2 Performance metrics

Collect:

- Parent and child process CPU consumption.
- Resident and peak memory.
- Jail-wide memory consumption.
- Allocation rates.
- Audio frame processing time.
- Deadline misses.
- Clock drift.
- Timing jitter.
- Queue occupancy.
- Queue high-water marks.
- Skip latency.
- Live takeover latency.
- Underruns and overruns.
- Encoder throughput.
- Listener continuity.
- HLS publication latency.
- Disk consumption.
- Network consumption.

Report distributions and maxima, not merely averages.

## 14.3 Workloads

Test:

- Single-station broadcasting.
- Multiple concurrent stations.
- Identical encoding profiles.
- Different encoding profiles.
- Icecast and HLS simultaneously.
- Live switching.
- Extended media playback.
- Remote streams.
- Lua-defined station policies.
- Dynamic graph reconfiguration.

## 14.4 Fault injection

Include:

- Stalled HTTP callbacks.
- Blocked outputs.
- Decoder errors.
- Encoder crashes.
- Unavailable storage.
- Malformed media.
- Live disconnects.
- Script infinite loops.
- Script allocation exhaustion.
- Invalid graph configurations.
- Failed configuration reloads.
- Database unavailability.
- Disk pressure.
- Log pressure.

Verify that unrelated healthy stations and outputs remain operational.

Conduct extended native soak tests.

Do not establish arbitrary performance claims or capacity targets before measuring representative workloads.

---

# 15. Non-negotiable engineering invariants

The successor must satisfy the following invariants:

- No production dependency on Liquidsoap.
- No production dependency on OCaml or OPAM.
- No requirement for Docker or Linux emulation.
- No mandatory proprietary audio processing dependency.
- No unbounded production queue.
- No duration-proportional retained production PCM.
- No callback dependency on the render path.
- No script execution on the render path.
- No blocked output interrupting healthy outputs.
- No silent loss of queued requests.
- No packetization-dependent audio duration.
- No unbounded clock catch-up bursts.
- No silent plaintext transmission of credentials intended for TLS.
- No unrestricted administrator scripting access to operating-system facilities.
- No activation of an invalid audio graph.
- No silent removal of required AzuraCast functionality.
- No successful qualification based solely on compilation or unit tests.

Every invariant must eventually have associated regression tests, fault-injection evidence or an explicit verification procedure.

---

# 16. Architecture decision records

Before implementing the replacement production pipeline, prepare architecture decision records addressing:

1. Integral Liquidsoap functional replacement.
2. Native audio graph architecture.
3. Graph execution model.
4. Audio block representation and ownership.
5. Buffer geometry and queue budgets.
6. Render execution and concurrency.
7. Clock domains and synchronization.
8. Resampling and drift compensation.
9. Control completion and event ordering.
10. Lua embedding and host API.
11. Script isolation and security.
12. Graph validation and reconfiguration.
13. Loudness analysis and DSP.
14. Source and scheduling compatibility.
15. Encoder sharing and muxing.
16. PostgreSQL migration.
17. Native FreeBSD service ownership.
18. Packaging and dependency licensing.
19. Qualification and benchmarking.

Each record must contain:

- Problem statement.
- Existing implementation.
- Relevant audit evidence.
- Candidate solutions.
- Mathematical or computational considerations.
- Performance implications.
- Security implications.
- Compatibility implications.
- Recommended approach.
- Rejected alternatives and reasons.
- Outstanding uncertainties.
- Validation methodology.

Do not present an untested architectural preference as a measured conclusion.

---

# 17. Incremental implementation roadmap

## Stage 0 — Immediate baseline repairs

Correct lifecycle, resampling, control starvation, callback blocking and immediate security defects.

Exit criteria:

- Native process regression tests.
- Packetization-invariant resampling.
- Measured control responsiveness.
- Stalled-callback continuity.
- Verified security corrections.

## Stage 1 — Architecture and compatibility investigation

Complete the Liquidsoap functional equivalence matrix.

Develop architecture decision records.

Produce an isolated native Lua embedding prototype.

Investigate the typed native audio graph.

Establish the native codec and benchmark environment.

Exit criteria:

- Comprehensive compatibility inventory.
- Native Lua feasibility evidence.
- Proposed graph architecture.
- Proposed scripting API.
- Native codec manifest.
- Reproducible benchmark methodology.

## Stage 2 — Bounded single-station vertical slice

Implement a minimal native graph or equivalent validated execution model supporting:

- Stateful file decoding.
- Bounded resampling.
- Cue and gain processing.
- Bounded transition windows.
- Explicit audio clock recovery.
- One MP3 Icecast output.

Retain the existing implementation as a comparison reference.

Exit criteria:

- Reference PCM equivalence.
- Bounded memory independent of media duration.
- Actual listener decoding.
- Measured timing behavior.
- Fault recovery evidence.

## Stage 3 — Integral programmable source execution

Expand the native execution architecture to support:

- Multiple source types.
- Fallback chains.
- Priority switching.
- Live ingress.
- Dynamic requests.
- Scheduled events.
- Lua-defined source composition.
- Validated runtime graph manipulation.
- Metadata and track boundary propagation.

Recover agreed missing Liquidsoap capabilities incrementally.

Exit criteria:

- Live and scheduling parity.
- Script failure isolation.
- Validated graph reconfiguration.
- Native source composition tests.

## Stage 4 — Delivery expansion

Implement and qualify:

- Independent output state machines.
- Write-progress deadlines.
- Multiple codec profiles.
- HLS lifecycle.
- Shared encoders.
- Independent muxers and transports.
- Remote relays.

Exit criteria:

- Blocked-output isolation.
- Validated listener matrix.
- HLS restart qualification.
- Encoder-sharing benchmarks.

## Stage 5 — PostgreSQL and application integration

Complete database portability, migration tooling and application compatibility.

This workstream may begin independently before earlier stages finish.

Exit criteria:

- Verified PostgreSQL schema.
- Copied-data migration rehearsal.
- Application functional tests.
- Backup and restoration tests.
- Rollback rehearsal.

## Stage 6 — Packaging and production qualification

Complete native FreeBSD packaging, installation, service isolation, security and controlled qualification.

Exit criteria:

- Reproducible package inputs.
- Clean-jail installation.
- Upgrade and recovery tests.
- Native soak tests.
- Controlled capacity evidence.
- Demonstrated independence from Liquidsoap.

---

# 18. Initial Codex assignment

Do not implement every phase of this brief simultaneously.

Begin with the following assignment:

1. Read AUDIT.md in full.
2. Inspect the current repository and establish its actual state.
3. Verify the audit's demonstrated defects.
4. Establish missing native regression tests.
5. Implement Phase Zero in small, reviewable patches.
6. Produce the comprehensive Liquidsoap functional equivalence matrix.
7. Investigate the native programmable audio graph.
8. Prepare architecture decision records for the bounded audio model, render execution, clocking and scripting architecture.
9. Produce an isolated native FreeBSD Lua 5.4 embedding feasibility prototype.
10. Investigate PostgreSQL portability as a separate workstream.
11. Identify dependencies, compatibility risks and unresolved engineering decisions.
12. Report results before proceeding to the replacement production pipeline.

Do not undertake a wholesale rewrite before the proposed architecture has been reviewed and approved.

The initial assignment authorizes baseline repairs, regression tests, architectural investigation and isolated feasibility prototypes.

It does not authorize production deployment, production database migration or irreversible architectural replacement.

## 18.1 Reporting requirements

For every completed implementation task, provide:

- Files changed.
- Technical rationale.
- Tests added.
- Native build results.
- Native test results.
- Measured results where applicable.
- Remaining limitations.
- Regressions or compatibility risks.
- Unresolved decisions.

For architectural research, provide primary-source references and distinguish demonstrated findings from proposed designs.

Maintain a clear record of what has been implemented, what has been investigated and what remains unqualified.

Do not report a subsystem as production-ready without appropriate end-to-end qualification.

---

# 19. Final architectural objective

The intended successor is a self-contained native broadcasting platform in which:

- Rust provides the audio execution machinery.
- Lua provides the integral programmable station environment.
- The native audio graph provides source composition and processing.
- PHP/Vue provides station administration.
- PostgreSQL provides persistent application state.
- FreeBSD provides the native operational foundation.

Liquidsoap must no longer be necessary.

Lua determines what should happen.

Rust determines how and precisely when it happens.

The objective is not merely to produce an engine that works. It is to produce a broadcasting engine whose correctness, reliability, security, compatibility and computational behavior can be demonstrated.