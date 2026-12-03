# Missing-mount protection milestone review

3 December 2026. Implemented and tested in the authoritative FreeBSD jail; the Windows checkout is a previewed mirror. This milestone implements the immediate missing-mount/catalog-protection request. Local-installation defaults, complete storage integration, S3, recording, remote staging and PostgreSQL migration remain separate workstreams.

## Revisions and scope

| Item | Identity |
| --- | --- |
| Authoritative working tree | `bsdbuild:/repos/azuracast-bsd` |
| Implementation branch | `milestone2/missing-mount-protection` |
| Pre-repair baseline | `b1b161d6881320a2624e0bbd43862ba6ecb17e12` |
| Implementation commit | `c7a719432469d30b6e6c571d93d6502a71ca581c` |
| Pinned upstream comparison | `reference/azuracast-0.24.1` at `f8b98eb07aa218ab240b9021b7d4fd56c785deea` |
| Composer lock SHA-256 | `adb43768ffda5de4983ac39a6bdb0fe4e3ba27410259c0c86448a94463d134b5` |
| Cargo lock SHA-256 | `702aafed6bc9504bcd22e12adfb35073462add183d2b265b143dae8d13efc032` |

The implementation is a coherent repair with its regression harness. The accompanying documentation/evidence commit records qualification separately. The reference branch remains unmodified. No remote push, production operation, database mutation, blanket reset or synchronization of build artifacts was performed.

After the implementation commit, byte comparison against Git blobs classified all 1,756 remaining modified tracked paths as CRLF-only differences and found zero substantive differences; see [dirty-state.json](dirty-state.json). Those existing differences and unrelated `.vscode/` files are preserved. No dependency manifest or lockfile changed.

## Behavior and rationale

`CheckMediaTask::importMusic()` now protects a storage location with existing media if a complete listing finds no processable, nonzero-size music files. It logs the condition and skips media/cover cleanup and quota writes. Scheduled and forced scheduled runs keep this protection; a newly empty library with no existing catalog is still allowed.

The explicit intentional-empty action is the pinned upstream CLI command, registered in `backend/config/cli.php`:

```sh
backend/bin/console azuracast:media:sync <station-id-or-shortcode> --allow-empty-storage
```

The flag is per invocation. The command warns that every station sharing the location is affected, reports skipped syncs as failures, and prints successful statistics. A filesystem error cannot be bypassed with the flag. This milestone supplies the CLI action; it does not add the upstream System Debugger button. The warning therefore points to the CLI rather than advertising an unavailable UI action. Full application CLI execution is unqualified below.

The adapter, iterator construction, entire lazy music enumeration and metadata reads are now inside the filesystem exception boundary. Cover enumeration is also completed before it can delete cover files, and cover-processing filesystem errors return before media cleanup/accounting. One location failing these reads does not stop the next location.

`CheckFolderPlaylistsTask` ports stable's checks that retain a folder while media remains in the catalog or the storage root appears empty. It catches filesystem failures per station and keeps processing other stations. The port retains its existing native-engine integration: it does not restore upstream Liquidsoap playlist-file dispatch.

Additional hardening is necessary beyond copying upstream: the local adapter previously skipped unreadable files/subtrees, and media sync skipped metadata failures. A partially readable location could therefore delete catalog entries even when the new all-empty guard did not apply. Local enumeration now reports these failures as `UnableToListContents`, and metadata errors abort the inventory. Missing storage roots are errors; absent optional subdirectories such as `.covers` remain valid. Folder root checks exhaust the lazy listing before treating a visible entry as evidence, so a later enumeration error cannot authorize folder deletion.

## Files changed

- `backend/src/Sync/Task/CheckMediaTask.php`: guarded inventory, nullable sync statistics, explicit allow-empty option and exception boundaries.
- `backend/src/Sync/Task/CheckFolderPlaylistsTask.php`: folder/cross-station safeguards adapted from stable.
- `backend/src/Flysystem/Adapter/LocalFilesystemAdapter.php`: fail on missing roots, unreadable entries and traversal/metadata errors instead of yielding a misleading partial inventory.
- `backend/src/Console/Command/Media/SyncCommand.php`: unchanged pinned upstream command.
- `backend/config/cli.php`: command registration.
- `tests/Storage/{run.php,fixtures.php,prepare_dependencies.py,qualify.py,README.md}`: native regression harness, isolated locked dependency preparation, reference comparison and reproducible procedure.
- This review directory: before/after/reference transcripts, lint and identity evidence.

## Native results

| Check | Result and limit |
| --- | --- |
| Native environment | FreeBSD 15.1-RELEASE-p7, amd64, unprivileged user `anne`. |
| PHP test tool build | PHP 8.5.13 CLI compiled and installed successfully into user-owned external cache; official distribution SHA-256 verified. This is a limited test runtime, not a complete application installation. |
| PHP compilation/syntax | All seven changed or added PHP files lint successfully; [native-lint.txt](native-lint.txt). |
| Corrected implementation | **19 targeted regressions passed, zero failures**; [after-native.txt](after-native.txt). |
| Original fork comparison | Same harness: 18 failures, one pass; [before-native.txt](before-native.txt). Demonstrates empty-library loss, relationship loss, uncaught lazy errors and permission-related partial inventory. Some failures also reflect the previously absent explicit override/statistics contract; this count is not 18 independent production defects. |
| Unmodified stable comparison | Same harness: 14 passed, five failed; [upstream-native.txt](upstream-native.txt). The qualifier expects exactly the five additional hardening failures and rejects unexpected reference behavior. |
| Application build/bootstrap | **Unqualified.** Complete Composer-installed application dependencies, extensions and services are unavailable. PHP lint is not application compilation/bootstrap qualification. |
| Full Doctrine/SQL/HTTP/UI integration | **Unqualified**, not counted as passed. The harness uses application-boundary doubles, including the catalog/entity manager. No real database, transaction rollback, deletion cascade or HTTP authorization has been qualified. |
| Real mount/ZFS fault injection | **Unqualified.** Mount loss is simulated by directory rename exposing an empty tree. Real unprivileged filesystem permission failures and recovery do execute on FreeBSD. |
| Full Codeception, PHPStan and PHP coding-standard suites | **Not run:** the full development dependency/application environment is absent. |
| Rust/broadcast tests | Not rerun: no Rust/audio changes. Prior Phase Zero evidence retains its original scope. No new broadcast qualification is claimed. |

Cases cover two independent libraries plus a second station sharing the first, empty/missing roots, unreadable root/file/subtree, lazy and metadata failures, cover enumeration, explicit intentional cleanup, inability to override errors, unaffected stations, recovery, retained media/folder relationships and continued legitimate deletion. Relationships in these task-level cases are represented by explicit test doubles; this does not establish real database cascade behavior.

The five failures reproduced on stable are unreadable files among readable files, unreadable subtrees, metadata retrieval failure, cover enumeration failure and a late failure in a folder-root listing. The complete result set now passes on the port.

## Dependencies and reproducibility

See [the procedure](../../../tests/Storage/README.md) and [native-environment.json](native-environment.json). The latter pins the tested implementation commit, exact file hashes, lockfile identities, private PHP version and five test package versions/references/archive hashes. The qualifier extracts immutable pre-repair/reference trees outside the working copy; it does not switch the implementation checkout. Expected comparison failures remain failures and are kept as diagnostic evidence.

The jail initially had no PHP. A private minimal CLI was built under `/home/anne/.cache/azuracast-qualification/` with fileinfo/ctype enabled; system packages and services were not changed. Its distribution checksum is `607602acaf0c3061818e9916ec44a058e8b3d43959a83862b9cd3ec7bf5b785f`. Test dependencies are drawn from the existing Composer lock into a separate cache, with no install scripts, plugins or application vendor changes. No runtime dependency is introduced by this repair.

## Compatibility and remaining limits

Unreadable entries now fail an affected local listing rather than disappearing from it. This conservative behavior also applies to other callers of that adapter and can surface existing permission problems. Administrators must restore access and rerun synchronization. `importMusic()` gains an optional boolean and returns statistics or null; existing callers ignoring its return remain compatible. The empty guard can retain stale catalog records indefinitely until storage returns or an administrator explicitly accepts an intentional empty result; that is the required preservation behavior.

The guard detects an empty inventory and explicit read failures. It does not attest mount identity, provide an atomic filesystem snapshot or detect every partially disappeared nested mount if other readable music remains. A successful inventory can become stale before cleanup. No new mount-control or ZFS API is introduced. Existing concurrent catalog-write and filesystem races require full integration/concurrency qualification.

The local callback optimization, S3 key validation, recording delivery, bounded remote staging, self-contained installation directories and PostgreSQL copied-data backup/restore remain unfinished. The [Memo 4 addendum](../upstream-parity/MEMORANDUM-4-ADDENDUM.md) continues to govern deployment: required state/database/media/recordings are within the jail tree by default, with remote storage optional.

Next milestone: provision the complete native PHP/Doctrine test environment and qualify real catalog/playlist relationships, shared assignments and recovery against a disposable database while establishing the self-contained local installation defaults. Keep S3 correction separate; recording/staging and PostgreSQL migration remain independently reviewable workstreams. No storage redesign or irreversible audio-pipeline replacement is part of this milestone.
