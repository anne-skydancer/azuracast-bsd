# Engineering Decision Memorandum No. 3
## General-Purpose Multi-Codec Broadcasting Architecture

**Status:** Architectural clarification  
**Applies to:** Original engineering brief and all subsequent amendments.

## 1. Fundamental scope

The AzuraCast BSD successor is a general-purpose internet broadcasting platform and an integral replacement for the Liquidsoap functionality required by AzuraCast.

It is not a broadcasting platform designed specifically for Second Life or any other particular receiving application.

Second Life compatibility is one qualification workload among many. It must not determine or restrict the underlying encoding architecture.

## 2. Codec diversity is a fundamental requirement

The following codecs must receive first-class architectural support:

- MP3.
- Ogg Vorbis.
- AAC-LC.
- HE-AAC.
- Opus.
- FLAC.

MP3, Ogg Vorbis and AAC-LC constitute the minimum mandatory implementation baseline. Existing additional codec capabilities must be preserved and qualified, with any implementation or compatibility limitations explicitly documented.

No codec shall be treated as the canonical encoded representation of station audio.

No existing encoding capability shall be removed merely to simplify implementation, reduce dependencies or accommodate a particular receiving application.

Additional codecs should be supportable without redesigning the core broadcasting engine.

## 3. Architectural separation

Establish four independent architectural layers:

1. Input decoding.
2. Native PCM processing.
3. Multi-codec encoding.
4. Container packaging and transport delivery.

The input format must not determine the output format.

The encoding format must not determine the internal audio processing architecture.

The delivery protocol must not unnecessarily constrain the available encoding capabilities.

Client-specific compatibility requirements belong to delivery configuration and qualification, not the core audio engine.

## 4. Encoding architecture

Develop a codec-independent encoder interface with typed codec-specific configuration.

Support simultaneous encoding of the same station audio into multiple formats, bitrates, quality levels, sample rates and channel configurations.

The common representation upstream of encoding shall be processed PCM associated with the native station audio timeline.

Investigate established native codec libraries and FFmpeg integration without prematurely committing to a single implementation strategy.

Evaluate implementations according to:

- Mathematical correctness.
- Audio quality.
- Computational efficiency.
- Memory consumption.
- Encoding latency.
- Native FreeBSD compatibility.
- Licensing.
- Maintainability.
- Fault isolation.
- Supported codec-specific features.

Do not develop replacement codecs unless measurements establish a compelling engineering justification.

## 5. Encoder sharing

Encoder sharing is an optimization intended to eliminate redundant computational work, not reduce format diversity.

The governing principle is:

**Decode once, process once per distinct processing graph, encode once per compatible encoding profile, distribute independently to compatible destinations.**

An encoding profile must include the complete encoding contract, including:

- Source PCM identity.
- Codec and profile.
- Sample rate.
- Channel layout.
- Bitrate and rate-control mode.
- Quality settings.
- Codec-specific options.
- Frame geometry.
- Initialization requirements.
- Metadata lifecycle.
- Timeline and discontinuity semantics.

Matching codec and bitrate alone is insufficient to establish compatibility.

Distinct encoding contracts must receive independent encoder instances.

Identical compatible encoding contracts should share encoder instances wherever technically safe.

Encoder sharing must not compromise audio quality, metadata correctness, transport independence or failure isolation.

## 6. Container and transport independence

Separate encoded audio packets from container packaging and transport-specific delivery.

Support qualified combinations of:

- Continuous MP3 streams.
- Ogg Vorbis streams.
- AAC streams.
- Opus streams.
- FLAC streams.
- Local Icecast delivery.
- Remote Icecast delivery.
- Compatible SHOUTcast relays.
- HLS delivery.
- Live broadcast recording.

Do not assume every codec is compatible with every container, transport or receiving application.

Maintain an explicit, versioned compatibility matrix.

Each delivery endpoint must retain independent buffering, connection state, timeout handling, cancellation and recovery.

A stalled destination must not interrupt unrelated healthy destinations.

## 7. Receiving application compatibility

Qualification must cover a representative range of receiving environments, including:

- Desktop media players.
- Browser-based radio players.
- Mobile applications.
- Internet radio receivers.
- Remote broadcasting infrastructure.
- HLS clients.
- Official Second Life Viewer.
- Firestorm.
- Vulkanstorm.

MP3 and Ogg Vorbis are general-purpose broadcasting formats with established audiences and infrastructure. Their inclusion is not contingent upon Second Life compatibility.

Second Life testing shall establish viewer-specific compatibility without imposing those limitations on the remainder of the broadcasting platform.

The project owner has experimentally observed streaming format limitations in Vulkanstorm despite its use of SoLoud rather than FMOD. Treat this as practical compatibility evidence, not proof of an inherent limitation in the Second Life protocol or the SoLoud library.

Do not require modifications to receiving applications to establish the successor's baseline broadcasting compatibility.

## 8. Configuration and administration

Preserve broadcaster control over:

- Output codec.
- Encoding profile.
- Bitrate.
- Quality.
- Sample rate.
- Channel configuration.
- Delivery protocol.
- Mount point.
- Remote destination.
- Metadata behavior.

Client-specific compatibility presets may be provided as optional configuration conveniences.

Such presets must not restrict the general-purpose capabilities of the engine.

## 9. Qualification requirements

Extend the benchmark and qualification plan to include:

- Simultaneous multi-codec broadcasting.
- Multiple quality profiles of the same codec.
- Compatible encoder sharing.
- Independent container packaging.
- Independent transport recovery.
- Encoder failure isolation.
- Metadata correctness across codecs.
- Long-duration playback.
- Listener reconnection.
- Live source transitions.
- Actual receiving-client decoding.

Measure computational savings from encoder sharing rather than inferring them solely from reduced encoder counts.

Verify that adding a new codec or encoding profile does not require modification of the core native audio graph execution machinery.

## 10. Immediate assignment

Incorporate this clarification into the existing architecture investigation, functional equivalence matrix, encoder design and qualification roadmap.

Update previous architectural documents wherever they imply:

- AAC as the sole or preferred universal encoded representation.
- MP3 or Ogg Vorbis as Second Life-specific compatibility formats.
- Codec consolidation as a substitute for encoder sharing.
- A fixed relationship between input codec and output codec.
- A fixed relationship between codec and transport.
- Unnecessary coupling between the engine and receiving applications.

Continue Phase Zero repairs and the previously authorized feasibility demonstrations.

This memorandum does not authorize an immediate rewrite of the encoding subsystem or production deployment.

## Final objective

Build a reliable, computationally efficient, extensible, general-purpose native FreeBSD broadcasting platform that preserves and ultimately improves upon the relevant capabilities of Liquidsoap.

Optimize computational redundancy, not functionality.

Preserve codec diversity, broadcaster choice and receiving-client interoperability.