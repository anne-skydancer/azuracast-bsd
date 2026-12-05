# AzuraCast-BSD — M7 Acceptance and M8 Implementation Authorization
## Durable Playback Feedback, Persistence and Reconciliation

## 1. Final architectural decisions

AzuraCast-BSD remains the active implementation project and will proceed through feature completion, native packaging, release qualification and production readiness.

The application backend feasibility decision is settled.

The governing architecture is:

| Component | Selected technology |
|---|---|
| Application backend | Existing PHP/Symfony |
| Broadcasting engine | Native Rust |
| Embedded scripting | Standard Lua 5.4 |
| Database | PostgreSQL |
| Streaming distribution | Icecast |
| Output formats | MP3, Ogg Vorbis, AAC and AAC-based HLS |
| Production service management | Native FreeBSD rc.d |
| Production packaging | FreeBSD pkg |

Do not initiate a Go or Rust rewrite of the existing PHP application.

The broadcasting engine must remain genuinely native Rust, not a C or C++ audio engine exposed through Rust bindings.

The separate Liquidsoap functionality and Lua 5.4 investigation will establish the remaining broadcasting primitives, scripting requirements and implementation roadmap.

Do not commence Lua integration during M8.

Shostakovich remains a separate future project. Its implementation is deferred until AzuraCast-BSD is completed.

## 2. M7 acceptance

Milestone 7 is accepted within its documented implementation and focused native qualification scope.

Preserve the accepted revisions:

- `53af18048` — implementation.
- `08179323f` — precise pacing measurements.
- `2db822bea` — contract, evidence and review.

Preserve all previously accepted milestone baselines and immutable evidence.

The following M7 contracts are authoritative:

- Emitted-frame playback timeline.
- Independent playback occurrence identities.
- Simultaneous source positions during overlapping transitions.
- Playback commencement based on emitted audio.
- Completion and interruption semantics.
- Station-scoped PostgreSQL occurrence uniqueness.
- Authoritative native playback metadata.
- Separation of audio, monotonic and calendar clocks.

Do not reintroduce the inherited five-second timestamp correction or three-second SSE delay.

Preserve the documented distinction between final-candidate qualification and earlier-candidate M5D lifecycle results.

## 3. M8 purpose

M8 is authorized.

This milestone concerns reliable playback event delivery, persistent application state, accurate broadcasting history and recovery following temporary service interruptions.

Its objective is to ensure that the application maintains an accurate and reconcilable account of what the native audio engine has actually broadcast.

The audio engine must remain capable of continuous broadcasting during temporary application or database unavailability, subject to available programming and the documented resource limits.

Playback history must distinguish confirmed observations from incomplete or unavailable information.

## 4. Existing implementation assessment

Begin by examining the current accepted M7 implementation.

Inventory:

- Playback occurrence identifiers.
- Lifecycle event types.
- Event sequence numbers.
- Event generation points.
- Feedback serialization.
- Persistent feedback storage.
- Delivery acknowledgements.
- Retry scheduling.
- Retention and expiration.
- Pending-record capacity.
- PostgreSQL transaction boundaries.
- Receipt persistence.
- Duplicate-delivery handling.
- Receipt and history retention.
- Engine startup and shutdown behaviour.
- Existing operator diagnostics.

Document the actual implementation before introducing changes.

Preserve working functionality and avoid replacing the existing mechanism without demonstrated necessity.

## 5. Existing feedback limits

The accepted implementation currently retains the following limits:

| Parameter | Existing value |
|---|---:|
| Retry lifetime | 300 seconds |
| Pending-record capacity | 64 records |
| Maximum record size | 20 KiB |

M7 introduced multiple lifecycle events per playback occurrence.

Consequently, previous assumptions concerning event production rates and pending-record capacity require reassessment.

Determine:

- Typical events generated per track.
- Additional events generated during crossfades.
- Events generated during live broadcasting.
- Events generated during skipping and interruptions.
- Peak event rates during short-track playback.
- Storage consumption per station.
- Recovery throughput.
- Expected backlog during temporary service interruptions.

Use measured workloads and deterministic calculations to justify retaining or revising the existing limits.

Do not introduce unlimited queues or retention.

Do not select new limits arbitrarily.

## 6. Playback event contract

Establish and document a versioned playback feedback contract consistent with M7.

The contract must define:

- Station identity.
- Engine execution identity.
- Playback occurrence identity.
- Event identity.
- Event type.
- Causal event sequence.
- Relevant emitted-frame positions.
- Source-media positions.
- Calendar observation timestamps.
- Completion or interruption information.
- Protocol version.
- Delivery acknowledgement semantics.

Retain existing identifiers and formats where they remain suitable.

Do not introduce redundant identifiers or additional protocol layers without justification.

Distinguish event creation, durable admission, attempted delivery, application persistence and acknowledged delivery.

These are separate lifecycle states.

## 7. Event ordering

Preserve causal playback event ordering across:

- Ordinary delivery.
- Temporary delivery failure.
- Repeated delivery.
- Application restart.
- Engine restart.
- Durable feedback replay.
- Overlapping playback occurrences.

Retain the M7 correction for events generated within the same millisecond.

Do not depend exclusively on calendar timestamps for causal ordering.

Examine sequence continuity and the relationship between execution identities and playback occurrence identities.

Define how the application handles delayed or out-of-order events without corrupting playback history.

## 8. Idempotent application persistence

Repeated delivery of an already accepted event must not create duplicate history or incorrectly modify a completed playback occurrence.

Review and, where necessary, correct:

- PostgreSQL uniqueness constraints.
- Event receipt persistence.
- Transaction boundaries.
- History creation.
- Completion and interruption updates.
- Duplicate acknowledgement behaviour.
- Concurrent event processing.
- Recovery following interrupted transactions.

Where practical, persist the event receipt and corresponding application-state changes within the same transaction.

Preserve station-scoped occurrence identity.

Ensure that simultaneous broadcasting activity on multiple stations remains independent.

Do not claim exactly-once physical playback.

The objective is idempotent application processing of observable playback events.

## 9. Durable feedback admission and delivery

Examine the relationship between the timing-critical audio pipeline and feedback persistence.

The audio processing path must not wait for:

- PostgreSQL transactions.
- Application HTTP responses.
- Feedback retry completion.
- Extended filesystem operations.
- Reconciliation processing.

Determine whether the current durable feedback mechanism provides sufficient separation.

Where changes are required, implement bounded asynchronous handling.

Define the point at which an event becomes durably admitted.

Document what can and cannot be guaranteed if the engine terminates before durable admission.

Preserve continuous audio processing during temporary application interruptions.

Do not claim that every emitted frame necessarily has a durable corresponding event if the implementation cannot guarantee that property.

## 10. Feedback expiration and capacity exhaustion

Implement explicit handling for feedback that cannot be delivered within its configured retention period or admitted within available capacity.

The application must be able to distinguish:

- Fully reported playback.
- Pending playback information.
- Incomplete playback history.
- Confirmed missing event ranges.
- Playback information that cannot be recovered.

Evaluate whether expired or undeliverable events require a compact persistent reconciliation record, an occurrence summary or another bounded representation.

Select the simplest mechanism that satisfies the demonstrated requirements.

Any reconciliation mechanism must itself have defined resource bounds.

Do not silently discard information and subsequently represent the affected history as complete.

Do not allow prolonged application unavailability to cause unbounded storage growth.

## 11. Reconciliation

Implement a practical reconciliation mechanism for playback history following temporary interruptions.

Investigate the minimum information required to reconcile:

- A commencement event received without a completion event.
- A completion event received after delayed commencement.
- A partially delivered occurrence.
- A missing sequence of events.
- Expired feedback.
- Pending-record capacity exhaustion.
- Application restart.
- Engine restart.

Reconciliation must preserve M7 occurrence semantics.

Where reliable retained evidence exists, use it to reconstruct the corresponding application state.

Where evidence is incomplete, record the uncertainty explicitly.

Do not reconstruct unobserved audio emission as confirmed playback.

Do not infer that a selected or prepared track was necessarily broadcast.

Avoid introducing a separate reconciliation service unless the existing application architecture demonstrably cannot support the required behaviour.

## 12. Unexpected engine termination

Establish appropriate handling of open playback occurrences following unexpected engine termination.

Distinguish:

- Graceful completion.
- Graceful interruption.
- Confirmed process termination.
- Last known emitted-frame position.
- Unknown final playback position.
- Subsequent engine execution.

A terminated engine must not leave the application indefinitely reporting an obsolete occurrence as actively playing.

Where the final emitted position cannot be established, represent it as unknown rather than inventing a precise completion time.

Preserve the last confirmed playback information.

Do not confuse an engine restart with continuation of the same playback occurrence.

## 13. Application-visible information

Provide clear application-visible representation of playback reporting and reconciliation state.

Determine the minimum necessary additions to existing administration and diagnostic interfaces.

Relevant information may include:

- Pending feedback count.
- Oldest pending event.
- Last successful acknowledgement.
- Incomplete playback history.
- Reconciliation status.
- Expired feedback.
- Engine execution status.
- Last confirmed playback position.

Prefer extending existing station diagnostics rather than introducing a separate management application.

Public now-playing information must continue to consume the authoritative M7 playback contract.

Do not publish obsolete or unconfirmed playback information as current.

## 14. Resource management

Establish explicit bounds for:

- Pending events.
- Individual event size.
- Persistent feedback storage.
- Reconciliation records.
- Retry frequency.
- Recovery processing.
- Receipt retention.
- Database growth attributable to feedback processing.
- Per-station resource consumption.

Measure ordinary and exceptional workload behaviour.

Evaluate the effect of multiple independent stations.

Preserve bounded audio processing and responsive station controls.

Do not introduce Redis, Valkey expansion, external message brokers or additional distributed infrastructure merely to implement playback feedback.

Use the existing native Rust engine, PHP application, PostgreSQL and appropriate local persistence mechanisms wherever sufficient.

## 15. Focused qualification

Use deterministic tests and short native broadcasting runs.

### 15.1 Ordinary operation

Verify:

- Normal playback commencement and completion.
- Repeated playback of identical media.
- Distinct occurrences with identical display metadata.
- Crossfade lifecycle reporting.
- Explicit cue processing.
- Track skipping.
- Live broadcasting transitions.
- Graceful station shutdown.

### 15.2 Delivery and persistence

Verify:

- Repeated event delivery.
- Delayed acknowledgement.
- Out-of-order delivery.
- Events generated within the same millisecond.
- Application restart.
- Temporary database unavailability.
- Interrupted application transactions.
- Durable replay after engine restart.
- Preservation of causal ordering.
- Absence of duplicate playback history.

### 15.3 Capacity and retention

Verify:

- Pending-record capacity exhaustion.
- Feedback expiration.
- Persistent storage limits.
- Recovery following extended logical interruption.
- Reconciliation of incomplete occurrences.
- Explicit reporting of unrecoverable information.

Use deterministic clock advancement or appropriately scoped test configuration where practical.

Retain separate qualification of production defaults.

Do not weaken existing assertions to accommodate implementation changes.

### 15.4 Unexpected termination

Verify:

- Termination during ordinary playback.
- Termination during a crossfade.
- Termination with pending feedback.
- Termination before acknowledgement.
- Subsequent engine restart.
- Accurate treatment of incomplete playback information.
- Absence of indefinitely active obsolete occurrences.

### 15.5 Actual broadcasting

Verify actual decoded listener audio during temporary application interruptions.

Include independent stations and representative Icecast and HLS outputs.

Confirm that feedback processing does not introduce unnecessary audio interruptions, timing errors or control starvation.

Retain the distinction between database evidence and actual audible playback evidence.

## 16. Regression preservation

Preserve all accepted M1–M7 contracts.

Repeat relevant regression controls where implementation changes affect the behaviour those controls cover.

Pay particular attention to:

- M4 native broadcasting.
- M5B application integration.
- M5C scheduling and requests.
- M5D lifecycle and recovery.
- M6 application correctness controls.
- M7 emitted-frame timing and playback occurrence semantics.

Where existing tests encode an obsolete protocol assumption, preserve the original accepted tests and introduce explicitly versioned qualification controls.

Document the reason for every qualification adaptation.

Distinguish final-candidate results from earlier-candidate results.

Do not relabel earlier qualification evidence as execution against a later revision.

## 17. Architectural boundaries

M8 must remain a focused implementation milestone.

PHP remains the application backend.

Native Rust remains responsible for broadcasting and authoritative audio state.

PostgreSQL remains the persistent application database.

Lua 5.4 integration belongs to a subsequent milestone informed by the separate Liquidsoap investigation.

Do not introduce:

- A backend rewrite.
- A new audio processing graph.
- A foreign-language audio engine.
- A new scripting subsystem.
- A replacement encoder architecture.
- A separate distributed messaging platform.
- Unrelated service-management or packaging changes.

Preserve the language-independent playback and feedback contracts wherever practical.

## 18. Development and qualification methodology

Continue implementation-first development.

Investigate demonstrated defects, define the required behaviour, implement narrow corrections and perform focused qualification.

Do not undertake one-hour, six-hour, 24-hour or seven-day endurance testing during M8.

The seven-day uninterrupted broadcasting qualification remains reserved for the feature-complete, frozen release candidate.

The final qualification environment must permit ordinary development and compilation workloads to continue on the same physical host.

## 19. Required deliverables

Provide:

1. Existing feedback architecture assessment.
2. Measured event production and resource requirements.
3. Versioned playback feedback contract.
4. Implemented durability and reconciliation improvements.
5. Justification for retained or revised resource limits.
6. PostgreSQL persistence and transaction changes, where required.
7. Operator-visible diagnostic behaviour.
8. Focused native qualification results.
9. Actual decoded listener evidence.
10. Exact implementation and evidence revisions.
11. Remaining limitations and deferred requirements.
12. M8 review and completion recommendation.

Document the relevant source paths, implementation decisions, reproducible qualification commands and evidence hashes.

## 20. Governing constraints

The corrected AzuraCast-BSD project directive remains authoritative.

FreeBSD remains the authoritative source, development, Git, build and qualification environment.

Windows remains the receiving mirror.

Use the existing unprivileged development account and private qualification environment.

Preserve accepted baselines and immutable evidence.

Do not modify production infrastructure or access production databases.

Do not install system packages, deploy production services, elevate account permissions or push Git changes.

Complete implementation and qualification on FreeBSD.

Commit implementation and evidence on the authoritative FreeBSD checkout.

Preview synchronization to Windows, perform the approved synchronization and verify mirrored content by SHA-256.

Document all implementation decisions, qualification limitations and remaining engineering work.

Stop at the M8 review gate.

Do not commence M9 or Lua implementation without explicit authorization.

## 21. Completion criterion

M8 is complete when playback feedback and application persistence operate under a documented, bounded and experimentally supported reconciliation contract.

Temporary application interruptions must not unnecessarily interrupt broadcasting.

Repeated delivery must not duplicate playback history.

Incomplete playback information must be identifiable and reconcilable wherever retained evidence permits.

Unknown playback information must remain explicitly unknown.

The accepted M7 audio timing and playback occurrence contracts must remain intact.