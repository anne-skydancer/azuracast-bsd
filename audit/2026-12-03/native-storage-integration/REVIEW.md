# Native storage integration and local-default milestone review

3 December 2026. All implementation and local commits were made in `bsdbuild:/repos/azuracast-bsd`.
The current native storage safeguards now have real application/Doctrine/MariaDB regression
evidence, supplementing the earlier task-double harness. Default installation is self-contained.
This does not qualify a complete host installation, PostgreSQL migration or broadcasting.

## Revisions

| Item | Identity |
| --- | --- |
| Authoritative implementation branch | `milestone3/native-storage-integration` |
| Starting revision | `c7bae814f563855667be92b298a455edadb40b10` |
| Native integration harness commit | `06fe541ab` — `test(storage): qualify native Doctrine catalog preservation` |
| Local-default implementation commit | `39d4166f1b85448f097e5ab6eac2d675f7002f61` — `feat(freebsd): default to self-contained local storage` |
| Tested implementation revision | `39d4166f1b85448f097e5ab6eac2d675f7002f61` |
| Original defective components | `b1b161d6881320a2624e0bbd43862ba6ecb17e12` |
| Stable reference, unchanged | `reference/azuracast-0.24.1` at `f8b98eb07aa218ab240b9021b7d4fd56c785deea` |

A separate documentation/evidence commit accompanies this review. GitHub noninteractive access
from BSD was verified with `ls-remote`. No remote push or production operation was performed in
this milestone. The Windows mirror is synchronized only after an explicit-path rsync preview.

## Changes and rationale

The new `tests/Storage/integration.php` boots the real application container, loads all 35 current
entity mappings, creates their schema, and uses the actual storage repositories, tasks, folder
transactions and command loader. It creates two independent station libraries and a third
station sharing the first. The same relative media pathname has distinct records in the two
independent locations; the shared station references the original location/media IDs.

Station creation already calls `Station::ensureDirectoriesExist()` through radio configuration.
It automatically creates local media, recording and podcast locations plus temporary/configuration
paths. That existing behavior is retained and now exercised against persisted entities; it was
not replaced by a new storage model. The default base-path calculation is also checked.

`tests/Storage/provision_native.py` obtains a complete PHP CLI extension set, MariaDB and supporting
libraries using FreeBSD's user-owned pkg catalog/cache. It extracts packages without executing
installation scripts, adding system users or registering services. PHP is launched with private
extension/library paths. Seventy package archives have recorded names, versions and hashes in
[package-identities.json](package-identities.json); subsequent provisioning reuses/verifies this
set instead of silently refreshing versions. Composer installed the locked dependency set,
including development dependencies, outside the checkout with no ignored platform requirements,
plugins or project scripts.

`tests/Storage/run_integration.py` initializes a new private data directory and schema for each
run. MariaDB accepts only a Unix socket (`--skip-networking`) and is terminated by its owning
runner afterward. No production database, normal rc service or deployment environment file is
used. The runner refuses a checkout containing `azuracast.env`. A baseline mode loads the exact
pre-repair media task, folder task and local adapter in the otherwise-current application
harness; its specific expected catalog-loss exception is retained as failed diagnostic evidence.
It is not a full historical deployment replay.

The host installer now defaults to `integrated`. It accepts `--mode distributed` explicitly,
ignores unused distributed placeholder addresses in integrated mode, selects local database
configuration, and adds `mysql` to the integrated application's installed rc dependencies.
The standalone rc script and database-configuration helper default to loopback. Distributed
configuration remains available; root execution updates only matching rc database host/port
keys through `sysrc`, preserving other administrator settings.

`freebsd/integrated/05-local-storage.sh` prepares application state, station and temporary roots
inside the jail, with current database data at `/var/db/mysql`. It creates a reserved local
`/var/db/postgres` path only when absent. Existing PostgreSQL directories are not reowned or
chmodded. This reservation is not a PostgreSQL service or schema migration. No mounts, ZFS
administration, file migration or recursive ownership changes are introduced. New application
roots use 0750, common temporary roots 0770 and new database roots 0700. The optional remote
storage adapters and explicitly shared libraries are retained.

## Before and after evidence

The [baseline database run](baseline-integration-native.txt) starts with two media records,
three folder associations and three playlist/media links. Simulated mount loss reduces these
to **one media record, one folder association and one playlist/media link**. Its expected
exception demonstrates actual persisted relationship loss, not an in-memory catalog model.

The [corrected database run](integration-native.txt) retains **two media records, all three
folder associations and all three playlist/media links** under the same fault. The unrelated
library continues to update accounting. Recovery preserves the same IDs and rows. Permission
denial on the root, a media file and a subtree executes against the real FreeBSD filesystem;
records survive each failure and recovery.

The real registered `azuracast:media:sync` command returns failure for an unexpectedly empty
populated location without the override. `--allow-empty-storage` explicitly accepts cleanup,
removing the shared library's record and both associated station playlist links while retaining
the independent library. Folder-relationship protection and legitimate intentional deletion
therefore execute through real repositories and MariaDB constraints. Shared storage is inventoried
once per location, not once for every station sharing it.

## Native qualification

| Check | Result |
| --- | --- |
| Platform | FreeBSD 15.1-RELEASE-p7 amd64, unprivileged user `anne`. |
| PHP runtime | FreeBSD PHP 8.5.13 CLI with the complete locked application's required extensions. |
| Composer platform requirements | Passed, including development packages; [platform output](composer-platform-native.txt). |
| Application bootstrap and schema | Passed: real container and all 35 current entity mappings on MariaDB 11.8.10. |
| Application/database integration | **12 checks passed**; includes bootstrap, defaults, IDs/relationships, failure/recovery and CLI acceptance. |
| Staged local installation | **Five native tests passed** for directories/modes, repeated execution/data preservation, existing PostgreSQL path preservation, invalid staging path rejection and local DB configuration preserving unrelated keys; [output](local-defaults-native.txt). |
| Existing task/filesystem regressions | **19 passed**, no failures; [output](task-regressions-native.txt). |
| Pinned reference comparison | 14 pass, five known hardening failures reproduced as expected; [output](upstream-comparison-native.txt). These failures remain failed reference evidence. |
| PHP syntax | Eight relevant PHP files passed lint; [output](native-php-lint.txt). |
| Shell syntax | Four changed/new shell entry points passed `sh -n`; [output](native-shell-syntax.txt). |
| Database teardown | Owned current and baseline servers stopped; runtime identities/logs record exit status. |

The new native runtime replaces the earlier dependency-availability limitation for these
specific application/database checks. It does not retroactively qualify unexecuted tests from
previous milestones. PHP is interpreted: package provisioning, application bootstrap, syntax,
regressions and actual broadcasting are separate kinds of evidence.

## Files and reproducibility

Integration work is in `tests/Storage/{provision_native.py,run_integration.py,integration.php}`,
with the reproducible procedure in [tests/Storage/README.md](../../../tests/Storage/README.md).
Installation policy changes are in `freebsd/install.sh`, `freebsd/integrated/{05-local-storage.sh,
my.cnf,README.md}`, `freebsd/webapp/{configure-db.sh,rc.d/azuracast,README.md}`, the environment
template and top-level installation documentation. Staged regressions are in
`tests/Storage/test_local_defaults.py`. The production PHP/Vue storage model is unchanged.

[Native environment](native-environment.json) and [baseline environment](baseline-environment.json)
record exact revisions, tested source hashes, platform/runtime identities and database isolation.
The Composer lock's original working-tree SHA-256 is
`adb43768ffda5de4983ac39a6bdb0fe4e3ba27410259c0c86448a94463d134b5`; its Git/LF blob identity is
`989aeb9c242478b65a905b01b70e76743b1697b3e74b76b6ad757e38a413d61c`. Composer normalized its line
endings during installation; the original CRLF bytes were restored and final database runs
used that original identity. Dependency contents and both application/Rust manifests/lockfiles
are unchanged. Cargo lock SHA-256 remains
`702aafed6bc9504bcd22e12adfb35073462add183d2b265b143dae8d13efc032`.

The final byte audit checks all 1,955 tracked paths: 1,954 match their Git blobs exactly, the
Composer lock differs only by line endings, and zero contain uncommitted substantive changes;
see [dirty-state.json](dirty-state.json). Earlier CRLF-only working-tree noise has normalized
without a bulk cleanup or committed source-content change. Unrelated `.vscode/` files remain
untouched. No build artifacts or private database files belong in the Windows synchronization.

## Limits and next milestone

Host-level integrated installation, package account creation, cross-account PHP/worker/SFTPGo/
engine access, rc startup/reboot and original root database-provisioning/credential handling are
**unqualified**. The build login has no root or host jail-administration access. Filesystem staging
uses the current unprivileged account in place of service accounts; it does not prove service
identity access. The historical database migration chain was not executed: current mappings
created the disposable schema. Mount loss is simulated by exposing an empty directory; no
actual unmount, ZFS operation or mount-identity attestation is claimed.

The media fixtures test catalog behavior, not audio decoding. HTTP authorization, Vue UI,
recording delivery, remote staging, backups/restoration, PostgreSQL migration and real listener
broadcasts remain unqualified or unfinished. Full unrelated Codeception/static-analysis suites
were not run. No Rust changes were made, so prior engine tests were not repeated.

Next: qualify a fresh integrated installation and restart in a disposable, root-capable jail/host
environment, including service identities and database provisioning. Correct S3 validation as
a separate small repair. Recording delivery and bounded remote staging remain separate engine/
transport work; PostgreSQL copied-data migration and backup/restore remain a parallel workstream.
The existing PHP/Vue application, multi-codec requirements and native FreeBSD authority remain
in force. Nothing here replaces the audio pipeline or deploys to production.
