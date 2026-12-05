# AzuraCast-BSD — M8 Acceptance and M9 Authorization
## Native Storage Completion and Recovery

## 1. M8 acceptance

Milestone 8 is accepted within its documented bounded implementation and focused native qualification scope.

Preserve the accepted revisions:

- `0d0abed92` — implementation.
- `851cf3a5b` — evidence and review.
- `be0dbeb03` — synchronization receipt.

Preserve all previously accepted milestone baselines and immutable evidence.

The version 2 playback feedback contract, asynchronous event admission, bounded durable reconciliation, idempotent PostgreSQL persistence and explicit unknown playback states remain authoritative.

Retain the documented limitations concerning pre-admission loss, journal loss, bounded retention, receipt cleanup and unobserved final playback positions.

Do not represent M8 as complete production or sustained resource qualification.

## 2. Governing architecture

The established architecture remains:

- PHP/Symfony application backend.
- Genuinely native Rust broadcasting engine.
- PostgreSQL database.
- Icecast streaming distribution.
- MP3, Ogg Vorbis, AAC and AAC-based HLS.
- Standard Lua 5.4 for subsequent advanced broadcasting programmability.
- Native FreeBSD services and binary package installation.

The separate Liquidsoap functionality and Lua investigation remains independent of M9.

Shostakovich implementation remains deferred.

## 3. M9 authorization

Proceed with native storage completion and recovery.

The objective is to complete the storage functionality required by AzuraCast-BSD while preserving reliable broadcasting, accurate media catalogues and independent station operation.

Retain the accepted storage architecture. Do not introduce an unnecessary storage orchestration subsystem.

## 4. Existing storage assessment

Inspect the accepted M2, M3 and subsequent storage implementation.

Document:

- Station media directories.
- Independent and shared storage.
- Multiple configurable storage locations.
- Recordings and artwork storage.
- Media catalogue synchronization.
- Directory traversal and enumeration.
- Storage availability detection.
- Missing-mount handling.
- Remote media handling.
- Temporary staging.
- Partial file cleanup.
- Storage recovery behaviour.
- Existing upstream storage functionality not yet implemented.

Distinguish implemented functionality from incomplete or unqualified behaviour.

## 5. Native filesystem support

Preserve filesystem independence.

The application must operate with appropriately configured local directories, ZFS datasets, UFS filesystems and supported mounted storage.

Investigate actual behaviour involving:

- FreeBSD nullfs mounts.
- Nested directories and mountpoints.
- Mounted network storage.
- Read-only storage.
- Temporarily unavailable storage.
- Storage restored after interruption.
- Filesystem capacity exhaustion.
- Directory and file changes during catalogue synchronization.

Do not require ZFS-specific operations for ordinary application functionality.

Filesystem provisioning and host mount configuration remain administrator responsibilities.

## 6. Storage availability and catalogue consistency

Preserve the distinction between an empty media directory and an unavailable storage location.

A temporarily missing mount must not cause deletion of valid catalogue entries.

Establish reliable behaviour for:

- Missing storage at station startup.
- Storage becoming unavailable during broadcasting.
- Storage returning after interruption.
- Partial directory availability.
- Nested mount availability.
- Interrupted catalogue scans.
- Concurrent media changes.
- Incomplete filesystem observations.

Where storage availability cannot be established reliably, retain existing catalogue information and report the condition explicitly.

## 7. Shared and independent storage

Preserve independent station programming and playback history.

Shared media storage must not imply shared playlist eligibility, station configuration or unrestricted media modification.

Examine:

- Independent media libraries.
- Shared media libraries.
- Multiple configured storage locations.
- Catalogue consistency across stations.
- Media removal and replacement.
- Shared-file references.
- Station-specific playlist and request eligibility.
- Independent recording destinations.

Avoid unnecessary physical duplication of media.

## 8. Remote media and staging

Examine upstream AzuraCast's supported remote storage and media mechanisms.

Determine which are required for native functional parity.

Implement missing required staging behaviour where justified.

Address:

- Incremental or bounded media transfer.
- Temporary file placement.
- Partial transfers.
- Interrupted transfers.
- Retry behaviour.
- File completeness validation.
- Concurrent access.
- Atomic publication of completed files where supported.
- Temporary file cleanup.
- Bounded local storage consumption.
- Recovery after process interruption.

Do not present partially transferred media as complete.

Preserve the existing outbound destination and station ownership contracts.

Do not introduce a mandatory external storage service.

## 9. Audio engine interaction

Storage operations must not unnecessarily interrupt the timing-critical audio processing path.

Investigate:

- Media preparation.
- Prefetching.
- Storage read interruptions.
- Unavailable upcoming tracks.
- Fallback programming.
- Recovery when media becomes available again.
- Resource consumption during media preparation.

Preserve the M7 emitted-frame timing contract and M8 playback reporting semantics.

Full-buffer preparation remains a documented engineering concern. Assess its interaction with storage, but do not initiate an unrelated audio pipeline redesign during M9.

## 10. Recording storage

Assess the existing recording storage configuration and lifecycle.

Define the required directory, naming, capacity and cleanup behaviour for station recordings.

Preserve independent station recording destinations.

Do not claim complete live recording functionality unless it has actually been implemented and qualified.

Coordinate remaining recording implementation with the feature-completion roadmap.

## 11. Operator-visible behaviour

Extend existing station and storage diagnostics where necessary.

Administrators should be able to distinguish:

- Available storage.
- Unavailable storage.
- Read-only storage.
- Incomplete media synchronization.
- Pending remote media transfers.
- Failed media preparation.
- Storage capacity limitations.
- Successful recovery.

Prefer extending existing administration interfaces rather than creating a separate management application.

## 12. Focused native qualification

Use deterministic filesystem fixtures, disposable storage directories and short native broadcasting runs.

Verify:

- Independent and shared media libraries.
- Multiple configured storage locations.
- Nested directory handling.
- Missing storage at startup.
- Storage interruption during broadcasting.
- Storage restoration.
- Catalogue preservation during unavailable storage.
- Interrupted and incomplete media transfers.
- Temporary file cleanup.
- Storage capacity handling.
- Independent station recovery.
- Actual decoded listener audio during applicable storage interruptions.

Use existing authorized qualification resources.

If actual mount manipulation, additional filesystem provisioning or external storage access requires host administrator involvement, document the exact proposed operation and request separate authorization.

Do not substitute simulated mount behaviour for actual mount qualification without explicitly identifying the distinction.

## 13. Regression preservation

Preserve all accepted M1–M8 implementation contracts.

Repeat relevant controls where implementation changes affect the behaviour those controls cover.

Pay particular attention to:

- M2 storage safeguards.
- M3 native storage integration.
- M4 broadcasting.
- M5C scheduling and requests.
- M5D lifecycle recovery.
- M6 shared-storage application contracts.
- M7 audio timing.
- M8 durable feedback and reconciliation.

Preserve original accepted assertions and document any necessary versioned qualification adaptations.

Distinguish final-candidate evidence from earlier-candidate evidence.

## 14. Development methodology

Continue implementation-first development with focused qualification.

Do not introduce an unnecessary storage abstraction, additional service or distributed infrastructure.

Do not commence Lua integration, backend replacement, permanent service-management integration or production packaging during M9.

No extended endurance testing is authorized.

The seven-day uninterrupted broadcasting qualification remains reserved for the feature-complete frozen release candidate.

## 15. Deliverables

Provide:

1. Existing storage architecture assessment.
2. Upstream storage functionality coverage and remaining gaps.
3. Implemented native storage improvements.
4. Storage availability and recovery contract.
5. Remote media staging and cleanup contract, where applicable.
6. Shared and independent storage qualification.
7. Actual filesystem and decoded audio evidence.
8. Resource bounds and remaining limitations.
9. Exact implementation and evidence revisions.
10. M9 review and completion recommendation.

Document relevant source paths, reproducible qualification commands and evidence hashes.

## 16. Governing constraints

The corrected AzuraCast-BSD project directive remains authoritative.

FreeBSD remains the authoritative source, development, Git, build and qualification environment.

Windows remains the receiving mirror.

Use the existing unprivileged development account and private qualification environment.

Preserve accepted baselines and immutable evidence.

Do not modify production infrastructure, access production databases, install system packages, elevate account permissions, deploy production services or push Git changes.

Complete implementation and qualification on FreeBSD.

Commit implementation and evidence on the authoritative FreeBSD checkout.

Preview synchronization to Windows, perform the approved synchronization and verify mirrored content by SHA-256.

Stop at the M9 review gate.

Do not commence M10 or Lua implementation without explicit authorization.

## 17. Completion criterion

M9 is complete when required native storage functionality operates under a documented and experimentally supported availability, consistency and recovery contract.

Temporary storage interruptions must not silently destroy valid media catalogue information.

Independent stations must remain independent.

Incomplete media must not be presented as complete.

Broadcasting must recover appropriately when storage becomes available again.

Accepted audio timing and playback reporting contracts must remain intact.