# M11 Phase A — distribution/dependency audit, initial findings

This is an implementation-phase audit, not an M11 completion or installed-readiness claim. Accepted M10 base is `552507d786a666011aab35f4f50504243ad15298`; source/evidence remain preserved. The preexisting Broadcast .gitignore line-ending difference is not part of M11.

## Native evidence

`native-audit-capabilities.json` records actual FreeBSD/tool/package/profile capabilities. `cached-package-metadata.json` contains 114 cached package identities, origins, licenses, dependencies and build options. `component-ledger-initial.json` classifies 17 major component groups; unresolved provenance/compatibility/security fields are explicit pending work, not assumed clean.

The existing owned ports checkout is sparse, pinned at `4213135db583e4cec375affcc888a3a1d7e0b5be`; relevant files are read through Git without changing the snapshot. Its `ftp/sftpgo` port is 2.7.6_3, with bundled source dependencies and templates/static assets. Source references/hashes are in `ports-reference-manifest.json`. No /usr/ports installation or Poudriere command is currently available. Native pkg 2.9.2 is installed and supports private staged package construction; this does not establish access to a clean privileged build/installation jail.

The accepted engine's ELF dependencies are FreeBSD base only. Its exact M9 binary can remain unchanged as a pinned package input; Rust source/accepted engine assertions must remain intact. Reproducible source-build provenance remains a separate package-construction requirement.

The accepted private Icecast binary resolves several libraries through an absolute qualification-cache path. It must not be copied as an installed distribution binary. M11 must rebuild the accepted listener-lock repair through a native package/ports mechanism with distributable runtime paths, retain the patch and repeat its shutdown control. Stock package equivalence is not assumed.

The corrected zstd 1.6.0 private library replaced bytes beneath an older package profile. That profile is evidence, not a reproducible corrected package. Package provenance must distinguish the corrected native dependency; do not ship a tarred cache and claim dependency closure. Python's accepted private mail-parser corrections remain preserved; whether Python is a production runtime dependency must be derived after Supervisor removal, rather than inherited automatically.

PHP 8.5.13 and required production extensions, PostgreSQL 18.7, Valkey 9.1.3, Nginx 1.30.8 and FFmpeg 9.0.2 remain qualified dependency baselines. Composer packages/lockfile and M10 no-dev production profile are retained. Frontend type checks are valid evidence but do not replace construction of actual Vite production assets. Node/npm, Composer, C/Rust/Go compilers and source-resolution tools belong in package construction, never ordinary installation.

## Required component findings

- **SFTPGo is mandatory capability**, not a dispensable optional component. Legacy installer 2.6.4 is unqualified and falls in an upstream path-confinement advisory's affected range. Current source candidate 2.7.6 matches the existing ports snapshot; selected archive hash matches ports distinfo, and its go.mod matches the exact pinned Git source. A private native build uses Go 1.27.4 and no system package changes. Native executable presence is not functional or installed qualification.
- **Centrifugo is retained.** Its PHP service publishes actual station now-playing/triggers. The inherited template enables insecure admin/API configuration and wildcard listeners; it is historical, not an acceptable production exposure template. Current source candidate 6.10.4 is pinned for compatibility/security evaluation, not silently declared qualified.
- **SFTP completion is an explicit investigation.** Existing common.upload_mode=2 is atomic-with-resume; actual source can rename partial uploads to the requested path on transfer error. App event handling, scanner visibility, resumability and preservation of existing destinations require targeted actual-client tests before selecting/repairing a completion contract.
- **Storage protection needs an SFTP-specific check.** Existing auth resolves the station-local home path; event handlers perform path-prefix operations. Neither those observations nor an open listener prove active-session missing-mount protection. Reproduce relevant behaviours using the private fixtures before corrective changes.
- **Source-tree layout is not installed layout.** Environment loads azuracast.env from the code root and derives station roots from its parent. Nginx, logs, generated configuration, host keys, staging, caches and persistent service ownership must be mapped outside package-owned code. Repair only necessary installed-runtime assumptions; retain configurable independent/shared storage.
- **Do not run the old installers.** Their compilation, pkg installation, world-writable temporary directories, manual dependency setup, writable source and historical Supervisor/topology assumptions are not M11's workflow. Keep history; package-time construction and explicit privileged installation replace those assumptions.

## Security and source review

`upstream/manifest.json` pins fetched official release/advisory responses. `component-source-pins.json` records exact commits, licenses and go.mod hashes. The 27 SFTPGo/Centrifugo advisory records in `upstream-advisory-ledger.json` still require exact-version, reachable-feature and actual built-dependency disposition. A current release label or clean Composer/Cargo scan does not establish parity. The legacy SFTPGo advisory reference is https://github.com/drakkan/sftpgo/security/advisories/GHSA-x8qh-7475-c5mp .

## Execution order and intervention boundary

1. Complete dependency closure, source/license/security applicability and build-option review; preserve accepted private corrections.
2. Construct conventional package payloads and native manifests/ports definitions: one main application package, separately packaged dependencies only where operationally justified. Sign repository metadata with private qualification keys; never put private keys in Git.
3. Reproduce/repair necessary installed layout, configuration, activation/schema and logging assumptions with focused native tests.
4. Provide a concrete administrator batch for a separate disposable installation jail: package/repository consumption, trusted account/directory ownership, native dependency services and actual jail start/stop. No host/build-jail changes or added privileges are inferred.
5. Qualify actual installed setup, two-station four-format broadcasts, mandatory SFTP/auth/transfer/catalogue/storage, TLS/proxy/IPv4/IPv6, rotation, upgrades/rollback/backups/removal/reinstall, then relevant regressions and M11 review/synchronization.

Existing fixture/compiler results remain candidate evidence. No development-tree result will be labelled installed-package qualification. No extended endurance run, production/NAS service modification, new language layer or Lua work is part of this phase.
