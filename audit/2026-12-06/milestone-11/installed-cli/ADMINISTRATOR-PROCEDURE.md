# M11 installed CLI qualification — administrator handoff

## Scope and current stop gate

Target only the disposable **azuracast-test** jail: initial JID24, host root `/jails/azuracast-test`, FreeBSD15.1-RELEASE-p8/amd64, IPv4 `10.8.0.101`, hostname `azuracast-test.skydancerfamily.net`. Use the jail name for execution; do not assume JID24 survives a restart. Automatic startup remains disabled and no public exposure is requested.

FreeBSD development/build/Git remain in **build-bsd**. The qualification jail receives installed artifacts, never a writable source checkout, a copied private development runtime or additional developer privileges. All commands below are for an already authorized administrator. The engineering account has executed none of the privileged steps.

**This is an executable prerequisite batch followed by a gated qualification procedure. A complete installed CLI test cannot run yet:** the published repository contains the three selected dependency roots and their build dependencies, not the main AzuraCast-BSD package, complete native bootstrap entry point, PHP/FPM/Nginx/PostgreSQL/Valkey/engine/Centrifugo distribution closure or final installed configuration. Do not copy the checkout into the jail, invoke the historical installer or substitute fault-injection operations to bypass that gap. No dummy success command is supplied.

The frozen package inventory reports66 archives, matching the administrator's66/66 build, zero failed/skipped/ignored, duration00:20:47. This handoff selects **26 packages: pkg plus the transitive runtime closure of repaired Icecast, SFTPGo and zstd**. It does not install all build tools, Go, Python or the entire66-package set. Dependency names, versions, origins, ABI and all archive checksums have been checked from package manifests. `package-closure.json` also preserves package installation hooks. Standard hooks create the SFTPGo system identity/sample files, update linker caches and documentation indexes; application services are not enabled or started. This does not select SFTPGo's package account as the eventual application lifecycle owner.

Accepted source/core evidence remains at `d6fe04f042c88dc5c97b941fa1b958a9be4b2ab7`, exact-source evidence at `b3646470ae0fa1674c541baadd02d551c6eb3377`; existing M1–M10/M11 checkpoints and immutable evidence are retained. The45 core/presentation,4 repair and21 configuration checks are not installed CLI acceptance.

## Frozen handoff

Authoritative source directory: `/repos/azuracast-bsd/build/qualification/m11-installed-cli/` in build-bsd.

Transfer archive in build-bsd:

```text
/home/anne/.cache/azuracast-qualification/application/milestone11/m11-cli-prerequisites-v1.tar.gz
```

Archive SHA-256: `c3e43627c7fff2279022cdba572d6b309c45cd02f9fa90675e497b2b30a419ce`.

Administrator script SHA-256: `a3586aa524dd8e04f08db02e5cfced767706f82611b9ab6da9288f70ef7c5b31`.

The bundle contains only the guarded administrator script, package archive hash/order/identity ledgers and manifest/install-hook inventory. **It contains no packages, private keys or credentials.** Verify its hash before extraction. `bundle-manifest.json` in the audit directory records each member. The archive is reproducibly generated with fixed ownership/modes/timestamps; this is handoff reproducibility, not a package reproducibility claim.

## Stage1 — host verification and trusted transfer

Use the existing administrator session on Gatekeeper, enter `/bin/sh`, then run this block. It creates private evidence and transfers the small handoff into the named disposable jail. It does not execute setup in build-bsd or change mounts, host services, firewall, DNS, PKI or jail startup settings.

```sh
set -eu
umask 077
jls -n -j azuracast-test jid name path host.hostname ip4.addr sysvshm sysvsem sysvmsg vnet
```

Verify the jail name, root, hostname, address and15.1-p8 userland agree with the supplied fixture. Record IPC settings: the accepted dedicated PostgreSQL contract requires private `sysvshm=new`, `sysvsem=new`, `sysvmsg=new`. If absent, report the discrepancy for a separate administrator decision; do not silently change the running jail or host. Record VNET status and the eventual reviewed public-port arrangement. The prerequisite batch does not require opening80/443.

Then:

```sh
host_evidence=$(mktemp /root/azuracast-test-m11-host.XXXXXXXX)
jls -n -j azuracast-test jid name path host.hostname ip4.addr sysvshm sysvsem sysvmsg vnet >> "$host_evidence"
mount -p | awk '$2 == "/jails/azuracast-test/packages/m11" && $3 == "nullfs" && ("," $4 ",") ~ /,ro,/ {print; found=1} END {exit !found}' >> "$host_evidence"
jexec azuracast-test /bin/hostname
jexec azuracast-test /bin/freebsd-version -u
test ! -e /jails/azuracast-test/root/m11-cli-prerequisites-v1.tar.gz
test ! -e /jails/azuracast-test/root/m11-cli-prerequisites-v1
jexec build-bsd /bin/cat /home/anne/.cache/azuracast-qualification/application/milestone11/m11-cli-prerequisites-v1.tar.gz > /jails/azuracast-test/root/m11-cli-prerequisites-v1.tar.gz
test "$(sha256 -q /jails/azuracast-test/root/m11-cli-prerequisites-v1.tar.gz)" = c3e43627c7fff2279022cdba572d6b309c45cd02f9fa90675e497b2b30a419ce
jexec azuracast-test /usr/bin/tar -tzf /root/m11-cli-prerequisites-v1.tar.gz
jexec azuracast-test /bin/mkdir -m 0700 /root/m11-cli-prerequisites-v1
jexec azuracast-test /usr/bin/tar -xpf /root/m11-cli-prerequisites-v1.tar.gz -C /root/m11-cli-prerequisites-v1
test "$(sha256 -q /jails/azuracast-test/root/m11-cli-prerequisites-v1/administrator.sh)" = a3586aa524dd8e04f08db02e5cfced767706f82611b9ab6da9288f70ef7c5b31
printf 'Host evidence: %s\n' "$host_evidence"
```

Do not continue if a test fails. An existing handoff path is an explicit stop, not permission to overwrite or recursively remove previous evidence. If repeating a completed transfer, verify the existing administrator-owned files against these exact hashes instead.

## Stage2 — nonmutating system preflight

On Gatekeeper, as the administrator:

```sh
jexec azuracast-test /bin/sh /root/m11-cli-prerequisites-v1/administrator.sh preflight
```

Expected: target/FreeBSD/architecture guards pass; dedicated repository link stays under `/packages/m11`; mount appears read-only; all26 archive hashes match; no AzuraCast-related service is running/enabled; known application/database data roots are absent. It creates only a new private `/root/m11-cli-qualification.*` evidence directory. It does not bootstrap pkg, initialize a package database, install packages, create users, initialize PostgreSQL/Valkey or start services. It records the current reserved-port threshold without changing it. Preserve its printed evidence path and the host mount/IPC record. Do not test repository write access by creating a file on the read-only mount.

If the kernel/userland version differs, the repository is unavailable/writable, hashes disagree, existing application state is found or an application service is enabled/running, stop and return the evidence. Do not force an installation, disable an existing service or remove data to make the check pass.

## Stage3 — install only the verified dependency prerequisites

After successful preflight and review of its output, the administrator may execute:

```sh
jexec azuracast-test /bin/sh /root/m11-cli-prerequisites-v1/administrator.sh install-dependencies
```

This repeats all preconditions. It copies the complete pinned runtime closure into a new private local staging directory and rechecks every archive **before executing package-management code**. It extracts only the pinned `pkg-static` executable from the verified `pkg-2.9.4.pkg`, verifies that executable's own digest, and uses it with an isolated configuration and empty repository-configuration directory. Local `pkg add` consumes only the staged paths. No network package repository is configured, updated or used; system repository/signature settings are unchanged. This local-archive trust is based on the administrator's reviewed build and verified hashes, not a claim that the local repository is signed.

Package hooks remain enabled so the native installation is real. `HANDLE_RC_SCRIPTS=false` prevents automatic rc service handling; explicit ordinary package linker-cache/sample/account hooks are retained. No `--force`, `--accept-missing`, `--no-scripts`, relocation helper or private cache-runtime installation is used. If pkg is absent it is installed from this local artifact. If a different pkg version exists, this explicit batch updates the disposable jail's package manager to2.9.4. Other preexisting runtime version/origin differences cause a stop, not a general upgrade. Existing matching packages can be retained during retry.

Expected: exact package identities match; package dependency/file-checksum checks pass; SFTPGo's package account exists; related services remain disabled/not running. It creates/updates only this disposable jail's package state, installed dependency files, normal package account/cache/sample artifacts and private qualification evidence. It does not install the application, create an application user/SSH login, initialize a DB, set service ownership, enable services, touch host infrastructure or change exposure. Standard package rc.d files are not permission to run standalone SFTPGo/Icecast as competing owners.

**Stop here after success.** Return the printed evidence directory and `run.log`, `result.txt`, `scope.txt`, package-before/after inventories, archive digests and process-before/after records. On failure retain the partial installed state and logs; report the exit status. Do not run autoremove/delete, change repositories or reset the jail automatically. A repeated exact prerequisite batch may retain matching package versions, but that is not proof of application reinstallation recovery.

## Stage4 — release the actual installed CLI test batch only when ready

The next executable administrator batch requires all of the following; no command name for a nonexistent installer is invented here:

1. A reproducible main AzuraCast-BSD package plus remaining runtime packages: PHP/FPM and extensions, PostgreSQL, Valkey, Nginx, accepted engine, Centrifugo and applicable media tools/assets. Record every identity/hash/option and the patched Icecast linkage. The66-package prerequisite build does not provide this entire distribution.
2. Package manifest/installed entry point, trusted root-owned selectors, application service identity, private data/config/log/ownership paths, scheduler uniqueness and native rc.d wiring. No writable developer checkout/vendor cache in the installation. No PHP root privileges or added privileges for the build account.
3. Fixed, recoverable administrator-only dedicated local PostgreSQL/Valkey preparation, without contacting Gatekeeper infrastructure. Native migration/baseline operations remain explicit installation/upgrade actions. Do not initialize over any cluster or regenerate existing credentials.
4. A reviewed80/443 arrangement compatible with the M10 unprivileged application lifecycle owner; no host-wide port policy, PF, DNS or proxy change is authorized by this handoff. If the disposable environment uses different ports for an intermediate test, record that deviation and retain default80/443 as an unmet gate.
5. Real service configuration/TLS and supporting-service readiness bindings. The original source-contract tests deliberately inject operations and cannot replace these observations.

Prepare/package those components in build-bsd; construction remains administrator-controlled. Publish a new pinned repository/input set and a checksum-verified installed test batch. The administrator then installs it only into azuracast-test. Do not execute historical `freebsd/install.sh`, silently build dependencies inside azuracast-test, or manually seed users/stations/queue records to simulate successful bootstrap.

## Installed CLI qualification sequence and evidence

Once Stage4 is satisfied, the administrator batch will implement this ordered matrix using the **actual packaged CLI**, with product-published commands and paths frozen in that batch. No optional web interface is introduced before this matrix passes.

| Sequence | Actual operation / required result | Evidence and stop condition |
|---|---|---|
| Fresh SSH console | Start on an empty installation; select CLI; answer language/default ports/bot-blocking questions. Dedicated local infrastructure, schema, files and native services initialize. No browser needed for infrastructure. | Full command/revision/package hashes, redacted transcript, exact exit, generated effective config, private modes/UIDs and observed readiness. No temporary15000 listener at any point. |
| Application handover | Use normal web URL from console. Fresh app redirects to existing registration; partial onboarding resumes; no duplicate first-admin/station/settings implementation. | HTTP route/status, existing application middleware behaviour; no account creation required by infrastructure bootstrap itself. Distinct infrastructure receipt; do not reset setup_complete_time. |
| Unattended fresh | On a separately prepared clean disposable filesystem/database instance, run the packaged defaults mode without a TTY. | Same effective defaults/config schema, generated private credentials and real readiness as console. No display prompt/listener. Clean fixtures are supplied explicitly, not created by destructive factory-reset commands. |
| Decline reinstallation | Invoke bootstrap on configured data; answer No/default. Repeat defaults mode without explicit reinstall authorization. | Byte hashes/database identities/service generations unchanged; no provisioning/restart or destructive implicit action. Exit/diagnostic recorded. |
| Authorize reinstallation | Explicitly consent through CLI; preserve users, station/media/playlist/storage records, files, keys/certs/ACME, valid zero/false/empty config values and credentials. | Before/after IDs, file hashes, private config backup, actual DB backup/migration results where applicable. Independent/shared libraries retain identities. No reset of application onboarding timestamp. |
| Interrupted configuration/provisioning | Interrupt at named durable stages and retry. Do not kill unrelated daemons or an entire build jail. | Failed-stage receipt, exact PID/generation, preserved prior files, same credentials, no duplicate cluster/process. Narrow failure windows must use the packaged operation, not substituted successful output. |
| Migration failure | Inject a reversible failure in the dedicated test DB or migration runner with exact command/restore plan in the later batch. | Nonzero exit propagates; no infrastructure completion, no later service activation; backup retained; explicit recovery/retry passes. Never corrupt a production or infrastructure DB. |
| Service/readiness failure | Cause a disposable configuration/port/service failure; preserve functioning configurations where practical. | No false completed receipt; ownership/protocol/HTTP checks fail; bounded diagnostics and retry; no duplicate process owners. |
| HTTPS | Exercise generated self-signed cert, then a dedicated supplied test chain/key, mismatch/invalid/unreadable/unsafe-permission negatives. | Actual TLS listener/chain, key correspondence, UID/modes, atomic preservation and rejection without unsafe activation. Test PKI stays inside the disposable fixture, not Gatekeeper PKI. |
| ACME failure/fallback | Keep existing client/challenge/renewal/account/reload implementation. With no public exposure, test nonfatal failed issuance with usable fallback. | Normal HTTPS remains usable; state preserved. Actual public HTTP-01 issuance/renewal cannot be claimed in this nonpublic jail; it requires separately approved reachability/domain qualification. No DNS/firewall/Vault changes. |
| Required supporting services | Observe local authenticated PG/current schema, Valkey, Nginx/FPM, workers/scheduler, engine/Icecast readiness as applicable, Centrifugo and mandatory SFTPGo under approved owners. | Real protocol/ownership/status records. Empty fresh app has no station broadcast yet; later full-stack tests retain decoded-listener and actual SFTP requirements. Live PID alone is insufficient. |
| Actual restart/boot | After CLI success, administrator restarts only azuracast-test, using its name and reviewed jail control. Keep host auto-start disabled. | Pre/post identities, readiness, no repeated migrations/credential generation, single scheduler, no temporary bootstrap listener. No restart is authorized by the prerequisite script. |
| Upgrade and repair | Install a later qualified package into existing persistent data; inject failed activation and exercise documented rollback/recovery. | Config/data/certs/keys preserved, validated DB backups compatible with source version, no automatic bootstrap listener. Reinstall is not a factory reset. |

For all stages distinguish selection/configuration, process admission, actual readiness and application onboarding. Record monotonic recovery timing where relevant. Do not infer audible playback from a queue/history record. Preserve accepted native broadcast controls and use actual decoded listeners when testing station behaviour; mandatory SFTP bulk/resume/discovery/ownership/missing-storage qualification is not satisfied by this dependency batch.

## Return and recovery

Report Stage1 host verification and Stage2/3 evidence paths, exit codes, exact package identities, deviations and whether any unexpected service or persistent data was found. Evidence may be copied out by the administrator; do not grant SSH/root access or make the root evidence directories world-readable for the engineering account. No passwords/private keys belong in the returned logs. Keep the read-only package mount and the disposable jail intact until reviewed cleanup instructions exist. No automatic jail deletion, recursive cleanup, rollback, package removal, Git push, production operation or web activation is included.
