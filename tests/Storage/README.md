# Native missing-mount regression harness

Run in the authoritative FreeBSD checkout as an unprivileged user. Tests create disposable directories under the process temporary directory, including mode-0000 files/directories. Do not run as root: root bypasses the permission failures being tested. The harness exercises production media/folder sync task methods and the production local filesystem adapter against locked Flysystem, MIME, Brick and Symfony Filesystem packages. Application entities, repositories, entity manager, scheduler iteration, queue and message bus are explicit test doubles in `fixtures.php`.

This is task and filesystem regression testing, not full Doctrine integration, real mounted-filesystem fault injection, HTTP authorization, broadcast or production qualification. The mount-loss simulation renames a directory to expose an empty underlying directory. Real FreeBSD filesystem permissions are used; no actual mount or ZFS administration is performed.

## Procedure

Use an existing suitable PHP CLI with fileinfo/ctype, or build the private toolchain described below. Keep dependency archives, binaries and result files outside the repository. No Composer install, lockfile modification or service installation is required.

```sh
python3.12 tests/Storage/prepare_dependencies.py /home/anne/.cache/azuracast-qualification/storage-deps
python3.12 tests/Storage/qualify.py \
  --php /home/anne/.cache/azuracast-qualification/php-cli/bin/php \
  --dependencies /home/anne/.cache/azuracast-qualification/storage-deps \
  --evidence /home/anne/.cache/azuracast-qualification/storage-results
```

The preparation script obtains only five packages at the immutable dist references in the existing `composer.lock`, records archive SHA-256 values, and supplies a private PSR-4 mapping. Most lock entries do not have upstream dist checksums: the recorded SHA-256 values identify the archives used, rather than asserting an independently published checksum. Network downloads use HTTPS and never execute package installation scripts or plugins.

The qualifier lints changed PHP files, runs the current implementation, then extracts `backend/src` from the exact pre-repair commit `b1b161d6881320a2624e0bbd43862ba6ecb17e12` and `reference/azuracast-0.24.1` into disposable comparison directories. It uses the same harness/dependencies for all three trees. Current code must pass. The original fork must reproduce catalog-loss behavior; the reference must pass all core cases and fail exactly the five additional hardening cases documented in the milestone review. Expected comparison failures are diagnostic evidence, not successful tests. Unexpected reference failures fail qualification.

Outputs include before/after/reference transcripts, PHP lint results, native platform/PHP identities, source and lockfile hashes, and exact test package identities. Run again after committing to associate the file hashes with the implementation commit. The qualifier reports targeted qualification only.

## Private PHP CLI used for this milestone

PHP 8.5.13 was built from the official distribution in user-owned cache directories, without modifying system packages. This limited CLI is a test tool, not a complete AzuraCast PHP runtime.

```sh
set -eu
work=/home/anne/.cache/azuracast-qualification/php-8.5.13
mkdir -p "$work"
cd "$work"
curl --fail --location https://www.php.net/distributions/php-8.5.13.tar.xz -o php-8.5.13.tar.xz
sha256 -c 607602acaf0c3061818e9916ec44a058e8b3d43959a83862b9cd3ec7bf5b785f php-8.5.13.tar.xz
tar -xf php-8.5.13.tar.xz
cd php-8.5.13
./configure --prefix=/home/anne/.cache/azuracast-qualification/php-cli \
  --disable-all --enable-cli --disable-cgi --disable-phpdbg --enable-fileinfo --enable-ctype
gmake -j4
gmake install
```

The tarball checksum was verified against the [official PHP release metadata](https://www.php.net/releases/index.php?json&version=8.5). Configuration, build and installation logs remain under the external cache directory.

## Explicit acceptance of an intentionally emptied library

On a complete application installation, run:

```sh
backend/bin/console azuracast:media:sync <station-id-or-shortcode> --allow-empty-storage
```

The command operates on the station's selected media location and therefore affects every station sharing it. Use the override only after verifying that the empty result is intentional. The option applies to that invocation; it does not disable protection for scheduled syncs. Filesystem failures still skip cleanup even with this flag. Without the option, an unexpectedly empty populated library logs a warning and keeps its records/accounting. The command returns failure for a skipped sync.

The CLI command is ported unchanged from the pinned release and registered in the existing command loader. Its full application bootstrap and database execution remain unqualified until the complete PHP/Doctrine/service environment is provisioned. The System Debugger override button is not ported in this milestone; warnings direct administrators to the available CLI mechanism.
