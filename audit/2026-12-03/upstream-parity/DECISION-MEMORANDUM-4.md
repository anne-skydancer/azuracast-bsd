# Engineering Decision Memorandum No. 4
## Preservation of Upstream Storage Architecture

**Status:** Revised following the read-only comparative review of azuracast-bsd and upstream AzuraCast.  
**Supersedes:** Earlier versions of Memorandum No. 4.

### 1. Governing decision

Preserve AzuraCast’s existing storage-location architecture.

The BSD fork retains configurable local and remote storage locations, independent station assignments and explicitly shared media libraries. These capabilities do not require a replacement storage subsystem.

Adapt platform-dependent integration, repair demonstrated gaps and qualify existing workflows.

### 2. Required storage semantics

Retain:

- The `StorageLocation` entity and existing identifiers.
- Independent media, recording and podcast storage assignments.
- Separate station libraries and explicitly shared libraries.
- Configurable local filesystem paths.
- Local, S3-compatible, Dropbox and SFTP adapters.
- Storage administration, station assignment and configurable backup destinations.
- Media processing organized by storage location, avoiding duplicate processing of shared libraries.

Each station currently selects one storage location per category. Multiple simultaneous media locations per station are not a mandatory extension.

Shared media locations share the underlying media records and library. Do not assume that they provide private station-specific copies or operating-system isolation.

### 3. FreeBSD and ZFS integration

A single host-managed ZFS pool may contain separate datasets for station media, recordings, shared libraries and persistent application state.

AzuraCast shall consume configured filesystem paths without depending on ZFS-specific APIs.

Two deployment arrangements are acceptable:

1. The host manages datasets and exposes their paths inside the jail.
2. The host delegates a dataset tree, allowing the jail administrator to manage child datasets and snapshots within that tree.

Pool creation and physical storage management remain host responsibilities. Dataset delegation requires explicit host and jail configuration; it is not currently supplied by the repository’s jail templates.

Do not require the PHP application or Rust audio engine to create pools or administer datasets.

Verify access for PHP, background workers, SFTPGo and engine processes. The current common `azuracast` account does not provide separate operating-system identities for stations.

Application storage quotas are accounting controls. Use filesystem quotas where enforced capacity isolation is required.

### 4. Storage availability and synchronization

Prioritize the missing-mount cleanup hazard identified by the review.

The fork lacks upstream’s protection against an unexpectedly empty media location. A missing mount that exposes an empty underlying directory can cause synchronization to remove existing media records.

Preserve catalog records when storage availability is uncertain. Distinguish an unavailable or unexpectedly empty library from an intentionally emptied library, with explicit administrative handling for the latter.

Relevant source:

- `backend/src/Sync/Task/CheckMediaTask.php`
- `backend/src/Flysystem/Adapter/LocalFilesystemAdapter.php`

The existing host-side media mirror is useful deployment infrastructure, but does not replace application-level protection against unavailable storage.

### 5. Administration and relocation

Preserve existing administration workflows and document their actual effects.

Changing a station’s media storage assignment is not a library migration: it clears station-related media associations, including playlist links and queue entries.

Changing a storage location’s path does not itself move files.

Station base-directory relocation moves eligible unshared local storage beneath the previous base directory and skips shared locations.

Qualification must cover reassignment, physical relocation and path changes as distinct operations.

Relevant source:

- `backend/src/Controller/Api/Admin/StorageLocationsController.php`
- `backend/src/Controller/Api/Admin/StationsController.php`
- `frontend/components/Admin/Stations/Form/AdminForm.vue`

### 6. Rust media resolution

Keep PHP authoritative for storage configuration, station authorization and media identity.

Correct the earlier characterization of the `cp` callback:

- Local storage returns the existing filesystem path with `isTemp=false`; it does not copy the media file.
- Remote storage materializes a local file with `isTemp=true`.

The Rust engine currently invokes this callback for local tracks too. Restoring upstream’s local-path fast path is an optional optimization that removes a callback request, not redundant local file copying.

Any optimization must preserve authorization, path containment and correct behavior after storage configuration changes.

Remote staging requires qualification for capacity limits, concurrent access, partial downloads, timeouts and cleanup. The current whole-file staging implementation has no explicit byte budget or unique per-request staging name.

Relevant source:

- `engine/src/media.rs`
- `backend/src/Radio/Backend/Command/CopyCommand.php`
- `backend/src/Flysystem/StationFilesystems.php`
- `backend/src/Flysystem/RemoteFilesystem.php`

### 7. Adapter and recording gaps

Retain all existing adapters and qualify them against actual services.

Reconcile the S3 validation discrepancy: the fork supplies `max-keys`, whereas inspected upstream uses the SDK argument `MaxKeys`.

Preserving recording storage assignments does not establish recording functionality. The inspected Rust harbor implementation explicitly leaves live-stream recording unimplemented.

Recording compatibility must include producing recordings, delivering them to the selected storage adapter, handling capacity exhaustion and maintaining application visibility.

Relevant source:

- `backend/src/Entity/StorageLocationAdapter/S3StorageLocationAdapter.php`
- `engine/src/harbor.rs`

### 8. PostgreSQL migration

Preserve:

- Storage-location IDs and shared references.
- All three station-to-storage relationships.
- Media, unprocessable-media, podcast and podcast-media references.
- Adapter configuration, credentials, paths and quota counters.
- Backup destination identifiers.
- Media uniqueness within each storage location.

Use the current entity mappings as the schema contract. Historical migrations contain different nullability and deletion behavior and cannot be replayed as an assumed equivalent PostgreSQL schema.

Explicitly verify case sensitivity, path uniqueness, foreign-key deletion behavior, large counters and generated-ID sequences.

Convert database backup and restore alongside the connection and schema migration. Existing commands invoke MariaDB utilities and MySQL-specific statements.

Local media paths are included by the existing media-backup workflow; remote-library contents are not thereby archived. Define and qualify their recovery arrangements.

### 9. Qualification and delivery

Demonstrate:

- Two independent station libraries.
- Two stations sharing one location.
- Custom mounted paths and, if selected, delegated datasets.
- Missing mounts, unexpectedly empty libraries and recovery.
- Reassignment and relocation without unintended loss of associations.
- Remote adapter playback and staging cleanup.
- Recording delivery and storage exhaustion.
- Backup restoration, including custom paths.
- Equivalent storage behavior after a copied-data PostgreSQL migration.

Source inspection establishes implementation presence, not successful runtime qualification. Record the exact native revision and relevant working-tree changes for each qualification run.

### 10. Scope

This memorandum authorizes no storage subsystem rewrite and does not expand existing implementation authorization.

Preserve working upstream behavior. Prioritize protection against unavailable mounts, then complete native storage integration, recording compatibility and PostgreSQL migration. Pursue performance optimizations after correctness and recovery behavior are demonstrated.