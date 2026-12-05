# AzuraCast-BSD — Milestone 7: Digital Audio Timing and Playback Accuracy

## 1. Purpose

Milestone 6 is accepted within its documented scope. All previously accepted implementation revisions and qualification evidence remain preserved.

Milestone 7 is authorized.

M7 is a digital audio engineering and software correctness task for a native FreeBSD automated radio broadcasting application.

Its purpose is to improve the accuracy, consistency and predictability of music playback, audio transitions, sample processing and public now-playing information.

This milestone concerns audio processing, mathematical correctness, timekeeping and application presentation. Cybersecurity investigation is outside its scope.

## 2. Engineering objectives

### 2.1 Sample and frame accounting

Examine the existing Rust audio engine's sample and frame accounting throughout the playback pipeline.

Establish consistent definitions for:

- Individual audio samples.
- Multichannel audio frames.
- Source-media sample positions.
- Resampled audio positions.
- Output frame counts.
- Track duration.
- Remaining playback duration.

Ensure that channel count, sample rate and numerical rounding are handled consistently.

Use integer frame accounting wherever practical to avoid cumulative floating-point timing errors.

### 2.2 Resampling correctness

Examine the existing resampling implementation and establish correct accounting for:

- Source and destination sample rates.
- Fractional conversion ratios.
- Internal resampler buffering.
- Filter delay.
- Partial input blocks.
- End-of-track processing.
- Remaining buffered samples.
- Transitions between media with different sample rates.

Preserve accepted resampling improvements.

Use deterministic audio fixtures to establish whether further implementation changes are necessary.

### 2.3 Playback clocks

Define the relationship between three distinct time domains:

- **Audio sample clock:** authoritative position within the generated audio stream.
- **Monotonic execution clock:** pacing and elapsed execution time.
- **Calendar clock:** scheduled programming and human-readable timestamps.

Avoid using calendar-clock adjustments to determine audio sample progression.

Establish how the engine maintains consistent playback pacing without accumulating timing errors across consecutive tracks.

### 2.4 Track transitions

Examine and, where necessary, correct the timing of:

- Ordinary consecutive playback.
- Gapless transitions.
- Configured crossfades.
- Cue points.
- Track skipping.
- Scheduled programme changes.
- Fallback audio.
- Transitions between automated and live programming.

Define precisely when an incoming track begins contributing audio and when an outgoing track ceases contributing audio.

Where tracks overlap, represent both playback positions correctly.

Preserve the intended audio characteristics and existing station configuration options.

### 2.5 Playback occurrence semantics

Establish a consistent vocabulary and mathematical definition for:

- Track selection.
- Track preparation.
- Cue position.
- Playback commencement.
- Transition commencement.
- Transition completion.
- Playback completion.
- Playback interruption.

Distinguish a prepared track from one that has actually contributed samples to the output stream.

Ensure that application playback history reflects the defined playback occurrence semantics.

### 2.6 Metadata and now-playing information

Define the relationship between actual engine playback and application-visible information.

Establish consistent semantics for:

- Current track identity.
- Playback commencement timestamp.
- Elapsed playback time.
- Remaining playback time.
- Track duration.
- Upcoming track information.
- Metadata changes during crossfades.

The engine should provide authoritative playback information derived from its audio timeline.

The application should consume this information rather than independently estimating playback progression from arbitrary timing offsets.

### 2.7 Remove unjustified timing assumptions

Examine the inherited five-second playback display adjustment.

Determine its original purpose, its mathematical effect and its relevance to the native Rust audio pipeline.

Replace or remove it where measured behaviour demonstrates that it is unnecessary or incorrect.

Do not substitute another arbitrary fixed delay.

Distinguish between:

- Engine playback position.
- Encoder buffering.
- Icecast delivery.
- HLS segment availability.
- Network delivery time.
- Listener-side buffering.

These are separate phenomena and must not be represented as a single universal playback correction.

## 3. Mathematical and computational approach

Document the relevant timing equations, rounding rules, conversion ratios and frame-count invariants.

Investigate cumulative timing error using deterministic numerical and audio-processing tests.

Where practical, simulate long sequences of playback frames computationally without requiring equivalent wall-clock broadcasting duration.

Use short real-time playback measurements to verify that mathematical expectations correspond to actual decoded audio.

Prefer narrow, evidence-driven implementation improvements over architectural replacement.

## 4. Focused audio qualification

Use representative, deterministic audio fixtures covering:

- Different sample rates.
- Mono and stereo material.
- Short and long tracks.
- Exact and fractional resampling ratios.
- Zero-duration and nonzero-duration crossfades.
- Partial processing blocks.
- Consecutive playback transitions.
- Configured cue points.
- Playback metadata progression.

Measure actual decoded PCM frame counts, transition boundaries, sample positions and timing observations.

Where useful, employ distinguishable tones, impulses and silence markers to identify exact audio boundaries.

Use short mixed-media playback runs to establish practical behaviour.

Do not undertake extended endurance testing during M7.

The seven-day continuous broadcasting qualification remains reserved for the feature-complete release candidate.

## 5. Application backend independence

The playback timing and metadata contract must remain independent of the application backend language.

The separate feasibility study concerning PHP, Go and Rust remains under consideration.

Do not begin an application backend rewrite during M7.

Limit changes to the existing application layer to those necessary to consume the corrected audio timing information and present accurate playback metadata.

Preserve the separation between the application service and the Rust audio engine.

## 6. Development environment

Continue using the existing authoritative FreeBSD development checkout and private audio qualification environment.

FreeBSD remains authoritative for source changes, compilation, Git commits and qualification.

Windows remains the receiving source mirror.

Use the existing unprivileged development account, local audio fixtures, disposable application databases and private broadcasting services.

No production deployment or infrastructure modification is required.

Preserve all accepted milestone baselines and their recorded evidence.

## 7. Implementation methodology

Follow the established development approach:

**Investigate → define the mathematical contract → implement → perform focused audio tests → refine.**

Do not redesign the entire audio engine.

Do not replace encoders, introduce new scripting systems or expand the application architecture.

Retain existing working functionality and repeat relevant regression controls where changes affect their behaviour.

The objective is to complete the implementation, not to maximize test duration or generate unnecessary qualification artifacts.

## 8. Deliverables

Provide:

1. A technical description of the existing audio timing model.
2. The corrected mathematical and computational playback contract.
3. Identified timing and sample-accounting defects, where demonstrated.
4. Implemented corrections with exact source references.
5. Focused deterministic audio test results.
6. Measured playback and transition observations.
7. The disposition of the inherited five-second adjustment.
8. A language-independent playback metadata specification.
9. Remaining audio engineering limitations and proposed subsequent work.

Record implementation commits on the authoritative FreeBSD checkout.

Preview synchronization to Windows and verify mirrored content.

Stop for review upon completion of M7. Do not commence M8 or unrelated implementation work without explicit authorization.

## 9. Completion criterion

M7 is complete when the native audio engine provides a clearly defined, mathematically consistent and experimentally supported playback timeline, and the application presents playback information consistent with that timeline.

The intended outcome is accurate, predictable music broadcasting with correctly timed transitions and metadata.