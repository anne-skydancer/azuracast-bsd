# Storage decisions and stable upstream parity baseline

Recorded 3 December 2026 in the authoritative FreeBSD working tree. This record supplements the Phase Zero review; it does not claim that upstream parity or storage runtime qualification has been achieved.

## Decisions and scope

Preserve the existing PHP/Vue storage-location architecture as directed by [Memo 4](DECISION-MEMORANDUM-4.md), subject to the [self-contained storage addendum](MEMORANDUM-4-ADDENDUM.md). These documents supply the storage requirements. The user's accompanying request establishes a separate stable upstream reference and a parity target. Memo 4 explicitly does not expand implementation authorization or authorize a storage rewrite.

All required application state, PostgreSQL data, station media and recordings must be within the jail filesystem tree by default. Ordinary local paths suffice; separate ZFS datasets are optional backing storage. No NAS, cloud service or other storage server is required for normal operation. Preserve S3-compatible, Dropbox and SFTP adapters as optional capabilities. The host manages pools; explicit delegation remains an optional administrator arrangement. The application and Rust engine must not acquire dataset-administration responsibilities.

Retain IDs, shared-library semantics, one independent storage assignment for each of media/recordings/podcasts, configurable paths and backup destinations. Shared libraries share underlying media records; the common service account does not supply station-level operating-system isolation. Application quota counters are distinct from enforced filesystem quotas.

## Authoritative reference

| Item | Recorded value |
| --- | --- |
| Authoritative working tree | `bsdbuild:/repos/azuracast-bsd` |
| Implementation branch at comparison | `milestone1/phase-zero` |
| Implementation baseline | `177a01959adb1641a156ed1a37ba97cb9333609a` |
| Latest stable release verified | AzuraCast **0.24.1**, 19 November 2026 |
| Stable reference branch | `reference/azuracast-0.24.1` |
| Exact upstream commit | `f8b98eb07aa218ab240b9021b7d4fd56c785deea` |
| Namespaced upstream tag | `upstream/azuracast-0.24.1` |
| Upstream remote | `https://github.com/AzuraCast/AzuraCast.git` |
| Common ancestor with implementation | `ed07ba4be7ed510949a5b25b51919b64ac6939d4` |

The official `stable` branch and `0.24.1` tag resolved to the same commit when checked. The reference branch contains the unmodified upstream tree and is not checked out over implementation files. Existing origin configuration is retained. No remote push is authorized or performed.

Upstream distinguishes numbered stable releases from the moving rolling channel: [release-channel documentation](https://www.azuracast.com/docs/getting-started/updates/release-channels/). Release identity and date are corroborated by the [pinned changelog](https://github.com/AzuraCast/AzuraCast/blob/0.24.1/CHANGELOG.md). GitHub's Releases listing/latest endpoint did not supply the current stable baseline; branch, tag and changelog were checked instead.

At comparison, revision reachability counts are 153 upstream-side and 84 fork-side commits since the common ancestor. The tree comparison reports 906 changed paths, 31,945 insertions and 74,058 deletions from reference to port. Neither count measures missing features: deliberate FreeBSD adaptations, Liquidsoap removal, the Rust engine, dependency changes and audit documents are included. Full path and commit inventories accompany this record.

## Source comparison findings

These findings compare exact committed trees, not line-ending noise in the native working tree.

| Area | Finding | Required disposition |
| --- | --- | --- |
| Storage model and resolution | `StorageLocation.php`, `StationFilesystems.php`, `RemoteFilesystem.php`, `LocalFilesystemAdapter.php`, storage administration controller and station assignment Vue form match stable upstream. | Preserve and qualify; no replacement subsystem. |
| Empty or unavailable library | Port `CheckMediaTask.php` lacks stable's unexpectedly-empty-library guard and explicit allow-empty mechanism. Lazy directory iteration is also outside the port's exception boundary. | Highest storage repair priority: protect records and isolate failures across locations. |
| Folder associations and administrative controls | `CheckFolderPlaylistsTask.php` differs substantially; stable's `Media/SyncCommand.php` is absent from the port. | Reconcile the complete media/folder sync and explicit administrative override workflow together, including debugger/API controls and permissions. A single guard is insufficient for full parity. |
| S3 validation | Port uses `max-keys`; stable uses SDK key `MaxKeys` in `listObjectsV2`. | Correct in an isolated repair and qualify with the supported SDK and actual S3-compatible service. Inspection alone is not a reproduced SDK failure. |
| Relocation | Station controller differs in removal of split supervisor configuration files, a deliberate BSD integration. Storage assignment form and storage controller match. | Preserve platform integration; test reassignment, storage path edits and physical base-directory relocation separately. |
| Track resolution | Fork `CopyCommand.php` adds the Rust callback path. Existing local resolution returns the current file path, not a copied file; remote resolution stages a local temporary file. | Keep PHP authorization and identity authority. Budget and qualify remote staging, concurrency, partial downloads, timeouts and cleanup. Local callback removal is optional optimization. |
| Recording | Rust harbor leaves live recording unimplemented. | Recording storage assignments do not establish recording compatibility; producing, storing and exposing recordings remain required. |
| PostgreSQL | Portability and backup tooling remain a separate unresolved workstream. | Preserve storage identifiers/relationships and validate copied-data migration and recovery before claiming compatibility. |

The native working tree's pre-existing CRLF-only modifications and `.vscode/` were preserved. No substantive implementation diff was present before these records were added. The Phase Zero Cargo lockfile remains unchanged; no application dependencies are changed by this reference/documentation work.

## Parity work and acceptance

Parity means preserving stable upstream's relevant user-visible functionality, API behavior, access controls and storage semantics on FreeBSD while supplying qualified native replacements for platform-dependent components. A reference branch alone does not deliver parity. Do not blanket-merge Linux deployment changes or restore Liquidsoap as the successor engine.

1. Reconcile unavailable/empty storage protection, folder-link preservation, per-location failure isolation and explicit intentional-empty handling. Reproduce missing-mount and empty-directory behavior using disposable data before correction; demonstrate retained records and recovery on FreeBSD.
2. Inventory stable security changes against actual port code, then reconcile applicable fixes in reviewable commits. Include playlist ownership, broadcasting permissions, public visibility, URL and media endpoint protections, and native package security status. Package versions from upstream containers are inputs to a FreeBSD dependency review, not instructions to install those container packages.
3. Reconcile remaining PHP/Vue/API/schema differences as coherent features. Changed or absent grouped-playlist and playlist import/export UI files already demonstrate that the application comparison extends beyond storage. Validate behavior across the PHP scheduler and Rust boundary rather than declaring UI presence sufficient.
4. Qualify local storage first: independent libraries, a shared library, custom paths, permissions across PHP/workers/SFTPGo/engine, capacity exhaustion, reassignment, relocation, and backup restoration. Demonstrate the self-contained default without external storage services. If dataset delegation is selected, qualify it separately.
5. Qualify optional remote playback/staging and real recording delivery per adapter. An unavailable optional remote library must not stop unrelated local libraries. Keep recording, multi-codec correctness and transport fault isolation visible as engine parity requirements.
6. Continue PostgreSQL portability independently: current entity mappings define the schema contract. Check IDs/sequences, three station relationships, shared references, uniqueness and case behavior, foreign-key deletion rules, large counters, credentials/configuration and backup destination IDs. Convert database backup/restore utilities too. Local-media backups do not establish remote-library recovery.

Maintain a parity ledger with upstream commit/feature, affected port paths, disposition (already present/adapt/replace/not applicable), regression evidence and native qualification status. A platform-specific exclusion requires a documented reason. The attached raw inventories begin that work; they are not a completed semantic review of every upstream commit. Pin each qualification run to the implementation revision, dependency identity and any working-tree differences. When a later stable release is adopted, create a new versioned reference and explicitly review its delta.

## Qualification status and limits

This update changes references and documentation only. Ref identity, source comparisons and synchronized document contents are verified. No new application build, PHP integration, storage service, PostgreSQL migration or broadcast qualification is claimed. PHP and FFmpeg were unavailable in the native jail during Phase Zero qualification; its Rust/Python results remain scoped to [that review](../milestone-1/REVIEW.md).

Implementation changes, tests and local commits remain authoritative on FreeBSD. Preview explicit-path rsync transfers before mirroring to Windows, exclude build artifacts and unrelated files, and preserve the original dirty state. This record introduces no storage rewrite, production deployment, database mutation or irreversible audio-pipeline replacement.
