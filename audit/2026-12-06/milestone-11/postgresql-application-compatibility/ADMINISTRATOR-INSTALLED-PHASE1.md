# Administrator batch — installed PostgreSQL/PHP initial application phase

## Verified prerequisite evidence

The original target preflight archive matches SHA-256 `285900aa8f5b2ba075361ec5d7507a96e3ad45edb3b9e7c58319eb599e0b5d3d`. All inventory commands report zero. azuracast-test is FreeBSD 15.1-RELEASE-p8/amd64, and interface 10.8.0.101 is now observed. Its 26 installed package identities match the reviewed inventory. PHP/PostgreSQL tools, standard PostgreSQL data directory and application data/code/configuration paths are absent. Mount output is jail-limited and includes fstab warnings; it does not establish host mount topology. No NFS or other storage change is needed for this batch.

## Scope and changes requiring administrator execution

This is a disposable-target package installation and initial application compatibility batch, not a production deployment or native bootstrap completion.

- Refresh/install all 62 checksum-pinned candidate packages at their normal /usr/local paths. Shared libraries already installed at the same name/version are deliberately refreshed from the exact candidate archive, not assumed byte-identical across builds. Preserve the old repositories and their evidence. This changes only azuracast-test's disposable package installation.
- Preserve the 26 preexisting package identities; assert the exact union with the candidate closure after installation. No unrelated package is removed. Installation uses the existing verified pkg-static, an empty repository directory, disabled repository automatic updates/plugins/rc handling, and topological local archives. Normal package hooks remain enabled and may create their standard service accounts or refresh caches.
- Create the new password-disabled, nologin OS fixture account/group m11pgqual. It receives no special group memberships or administrative privileges. If that identity or known database/application paths already exist, stop for review. No permissions or privileges are added to anne.
- Run only the unprivileged fixture PHP and its private PostgreSQL server. The server has a new 0700 cluster/socket, no TCP listeners and a non-superuser SQL application role. It uses standard installed binaries/libraries/ICU data; no relocation adapter, LD_PRELOAD or private library path is used. Both fixture processes share the disposable OS fixture identity; production service-identity separation is not qualified by this test.
- Exercise separate fresh and baseline-upgrade databases, mapping/schema consistency, non-superuser application connection, no-JIT availability, ORM persistence, bound types/JSONB, conflict-ignore, rollback and subsequent connection use, real application --bootstrap setup repetition/onboarding preservation, default storage metadata repeatability, and real application pg_dump/transactional psql restore.
- Bound each PHP phase to 180 seconds, SQL statements to 30 seconds and lock waits to 5 seconds. Stop the owned cluster after tests, record its post-shutdown status and retain data/logs/account/packages for review. No PostgreSQL/Valkey/application rc services are started or enabled; do not activate Icecast, SFTPGo or any production process.

The fixture runs the accepted database/application setup commands, not a parallel provisioning implementation. It uses frozen source 2e531489a26d with unchanged application code at the current engineering revision and the twice-constructed fresh production vendor artifact. It is not installation of the main application package. No audio or HTTP authorization qualification is claimed.

Concurrent queue claiming, feedback/reconciliation, outage/reconnection/transaction retry, controlled interruption of application setup, all workflow state-preservation cases and complete native bootstrap remain open. Deliberate unique/restore errors are expected negative controls and must be distinguished from unexpected server errors. A zero phase exit does not establish complete application compatibility, performance acceptance or security parity. Advisory assessments remain separate.

## Frozen input

Inside build-bsd:
`/home/anne/.cache/azuracast-qualification/application/milestone11/pg-installed-batch.uzjcqtao/m11-pg-app-batch-v1.tar.gz`

SHA-256: `bceaec90b48e0ea7081c6b66305efd114a2a78c1fa3585fb3f7f61fc6b9977a4`

Size: 85439608 bytes. Contains 62 candidate package archives and 14,130 regular members, plus explicit root-owned 0755 directories. All member hashes, paths/types and modes were checked after construction; the receipt is installed-batch-v1.json. Source and fresh vendor archives are hash-pinned; no private qualification vendor tree is copied. The bundle contains no database credentials or private runtime state. Read the staged administrator.sh and test scripts before executing.

## Host-side staging on Gatekeeper

Do not overwrite an existing destination archive; preserve it and select a fresh filename if necessary. Copy only this prepared bundle into the disposable jail:

```sh
set -e
test ! -e /jails/azuracast-test/var/tmp/m11-pg-app-batch-v1.tar.gz
test ! -L /jails/azuracast-test/var/tmp/m11-pg-app-batch-v1.tar.gz
install -o root -g wheel -m 0444 /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/pg-installed-batch.uzjcqtao/m11-pg-app-batch-v1.tar.gz /jails/azuracast-test/var/tmp/m11-pg-app-batch-v1.tar.gz
sha256 /jails/azuracast-test/var/tmp/m11-pg-app-batch-v1.tar.gz
```

Verify the hash above before continuing. Then enter the disposable jail as administrator using the established access method (`jexec azuracast-test /bin/sh` on the host) and run:

```sh
set -e
inputs=$(mktemp -d /var/tmp/m11-pg-app-inputs.XXXXXXXX)
chmod 0755 "$inputs"
tar -xpf /var/tmp/m11-pg-app-batch-v1.tar.gz -C "$inputs"
/bin/sh "$inputs/m11-pg-app-batch-v1/administrator.sh" run
```

This batch is intended for one reviewed execution. If interrupted or failed, preserve the printed evidence directory and do not rerun/delete state blindly. A failed initial setup leaves evidence and package/account state for an explicit recovery plan. Do not initialize a standard PostgreSQL data directory manually.

## Return evidence

The batch prints its /var/tmp/m11-pg-app-batch.* evidence directory and archive SHA-256, with root and fixture logs. Please return exit status/output and provide a new readable archive copy in build-bsd, suggested `/repos/m11-pg-app-phase1-evidence.tar.gz`. Preserve root originals and permissions. If that path exists, use a distinct name. No production infrastructure PostgreSQL, Gatekeeper service, mount or package repository pointer should be changed.

## Preparation qualification limits

Native shell/PHP syntax, help, unprivileged administrator denial, wrong-jail PHP denial and staged class loading pass. The actual target test harness has not yet been executed. An early preparation assertion assumed PHP fatal diagnostics would be on stderr; this profile reports them on stdout. The guard was already functioning; the check now accepts either stream. This was a preparation-check defect, not an installed application result. Earlier preparation stages are retained in the private cache.
