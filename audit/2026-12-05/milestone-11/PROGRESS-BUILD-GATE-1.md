# M11 progress at the first package-construction intervention gate

M11 remains **in progress**. This is not its final review or an installed-readiness claim.

## Verified resumption

Checkpoint `d74cb6a14be73026cda6160ad0b746d545f11bb1`, all archived artifact hashes, both native candidate executables, nine accepted private binary identities and four accepted private security-patch files were verified after maintenance. The engineering account is still UID/GID 1001 with no additional groups. Poudriere reports 3.4.8 and the administrator-provided FreeBSD 15.1-p8 build jail. The p7-to-p8 kernel change is explicitly recorded in `resume-verification.json`.

## Prepared package construction

Commit `c6f3756b657f4d372d98790c101ee1c8ed3d683f` prepares the first administrator batch and frozen overlay archive. `ADMINISTRATOR-BATCH-1.md` gives the exact reviewed commands, checksums, affected paths, expected outputs and recovery. No package construction was invoked by the engineering account.

The native overlay's distinct Icecast package preserves the accepted source correction: applying its patch to the verified original source produces byte-identical accepted `admin.c`. SFTPGo and zstd use the pinned stock ports. The administrator's current ports snapshot already has zstd 1.6.0. Valkey is 9.2.1 there versus accepted 9.1.3; its source/security/compatibility disposition must be resolved rather than silently updating the baseline. The first batch deliberately excludes Valkey.

## Implemented and focused-qualified source work

Exact source `4c6cfd1f764b15be3dd4f7eed5f0b3a6d35b21e1` separates explicitly selected runtime configuration and persistent data from read-only package code, without replacing the accepted lifecycle architecture. See `freebsd/native-services/INSTALLED-CONFIGURATION.md`.

Demonstrations and repairs:

- Source-profile defaults did not provide the required installed external-file/data layout. New trusted bootstrap selectors supply it while retaining legacy profile defaults.
- The existing filtered/double-loaded configuration path discarded zero values. `NATIVE_SFTPGO_ENABLED=0` now disables listener exposure; explicit empty PostgreSQL passwords are also preserved.
- The pinned dotenv parser silently discarded an unfinished final multiline value. An ephemeral final parse marker checks complete consumption with the existing parser, without modifying dependencies. Valid multiline settings remain supported.
- Explicit missing/unreadable/malformed files block application/container start and native dependency probes before fallback connections. Configuration file contents cannot redirect the selected file, data root or bootstrap-pinned lifecycle state.
- Bare native stop/status remain independent of application/database initialization. The focused test actually started and stopped a verified native owned process while its selected configuration was malformed.
- The CLI retains secret-safe errors and exposes only the fixed, non-sensitive new configuration diagnostics. No raw parser exception/content is published.

**21/21 focused configuration checks pass**, plus level-6 PHPStan and PHP syntax. **57/57 unchanged native lifecycle controls pass** on p8, including two independent stations, MP3/Ogg/AAC/AAC-HLS decoding, authorization, duplicate prevention, invalid-candidate preservation, dynamic station lifecycle, crash recovery, private PostgreSQL/Valkey interruption/restoration, durable feedback replay and final cleanup. Source before/after hashes match the frozen revision. Nine actual decoded listener artifacts are preserved losslessly. No owned residue or Supervisor remained.

`configuration-contract` preserves the earlier failing demonstration, candidate corrections and the frozen focused results. `bootstrap-regression` and `bootstrap-qualification-summary.json` contain the actual native evidence. These runs execute the engineering source/private profile, **not installed packages**; they do not satisfy M11's distinct installed-service/SFTP/boot gates. Accepted M1–M10 assertions, immutable audit trees, engine and dependency lockfiles remain untouched.

## Pending work, separated by kind

**Missing implementation/distribution:** main application package/ports integration and dependency closure; Centrifugo package metadata/version stamping and native parity disposition; installed trusted service identity/bootstrap templates, configuration/setup/state/activation and administrative recovery; PostgreSQL migration/backup workflows; native logging/rotation; upgrade/rollback/removal/reinstall mechanisms.

**Demonstrated behaviours requiring targeted investigation:** SFTPGo atomic-with-resume error publication, complete-file catalogue discovery and protection of a previously valid destination; SFTP authentication/event path and active-session missing-mount enforcement. Reproduce through actual clients/application callbacks before narrowly scoped repairs. Preserve legitimate resumable uploads and upstream application-managed credentials. Do not substitute system SSH accounts or classify mandatory SFTP as dispensable.

**Outstanding qualification:** administrator Poudriere build results and actual package manifests/options/hashes/security disposition; clean repeatable construction; separate disposable installation jail; actual installed account permissions/privilege drop and boot/shutdown; complete installed two-station four-format broadcasts; mandatory password/key SFTP, recursive/concurrent/interrupted/resumed uploads, library isolation/sharing, discovery, revocation and storage protection; TLS/proxy/IPv4/IPv6; rotation, upgrades/failed activation/restore/removal/reinstall. The 27 additional component advisory records require applicability and actual compiled dependency assessment; no clean-parity claim is made.

Native live recording, bounded decoded PCM preparation, full storage compatibility, representative long-form mixed-codec/resource work and the final frozen release-candidate endurance run remain carried forward. No M12, Lua, Go orchestration/interpreter, Rust replacement, production deployment or Git push was undertaken. Package construction remains administrator-controlled. The next external input is the outcome/log/repository paths from administrator batch 1.
