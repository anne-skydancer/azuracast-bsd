# AzuraCast-BSD — Milestone 11
## Native FreeBSD Packaging, Installation, Upgrades and Operational Recovery

**Authorization:** M11 implementation and focused native qualification.

**Prerequisite:** Accepted M1–M10 baselines.

**Governing document:** The corrected AzuraCast-BSD full engineering brief remains authoritative. This milestone supplements its requirements and incorporates the accepted M10 architecture, Kea amendment and mandatory SFTP clarification.

---

## 1. Objective

Transform AzuraCast-BSD from a qualified native engineering working tree into a reproducibly packaged, installable, configurable, upgradeable and recoverable FreeBSD application.

The installation must follow established FreeBSD administrative conventions.

An administrator must be able to install AzuraCast-BSD without maintaining a source checkout, compiling application components or manually assembling its runtime dependencies.

The resulting installation must support:

- Native FreeBSD package management.
- Deployment inside a FreeBSD VNET jail.
- Native service management through rc.d and azuractl.
- Secure initial configuration.
- PostgreSQL initialization and migration.
- Independent radio stations.
- Configurable local and network-mounted storage.
- Mandatory application-managed SFTP capability.
- Predictable upgrades.
- Documented backup, rollback and recovery.
- Clean administrative removal.

M11 establishes the distribution and operational foundations. It does not declare the application feature-complete or production-ready.

---

## 2. Authoritative engineering environment

FreeBSD remains authoritative:

`bsdbuild:/repos/azuracast-bsd`

Windows remains the receiving mirror:

`C:\Users\annes\source\repos\azuracast-bsd`

All authoritative source changes, native builds, package engineering, qualification and Git commits must occur on FreeBSD.

Synchronization must be previewed, performed from FreeBSD to Windows and verified using SHA-256.

Preserve accepted M1–M10 implementations, assertions, dependencies, evidence and synchronization receipts.

Accepted M10 references:

- Final exact-source qualification: `c93b363e819e7abb90f0af102906eb73bdbb1d8a`.
- Final receiving revision: `552507d78`.

The existing accepted M9 audio engine must remain unchanged unless a narrowly scoped, demonstrated packaging or installed-runtime defect requires an explicitly documented repair.

No Git push is authorized.

---

## 3. Architectural constraints

Retain:

- Native FreeBSD.
- PHP/Symfony backend.
- Native Rust audio engine.
- PostgreSQL.
- Icecast.
- MP3, Ogg Vorbis, AAC and AAC HLS.
- Native storage integration.
- Native rc.d and azuractl lifecycle architecture.
- Valkey, pending a separately justified architectural disposition.
- Mandatory SFTP capability, preferably through the existing SFTPGo integration.
- Standard Lua 5.4 as the future programmable audio-policy language.

Supervisor is not a production dependency.

Do not introduce:

- Docker.
- Linuxulator.
- Linux virtual machines.
- systemd compatibility.
- Liquidsoap production dependencies.
- MariaDB or MySQL.
- SHOUTcast.
- Proprietary Stereo Tool.
- General-purpose replacement process supervisors.
- Mandatory infrastructure-specific integrations.

AzuraCast-BSD must not require ZFS, NFS, Cloudflare, a particular NAS, a particular DNS provider or a particular reverse proxy deployment.

Do not hardcode the administrator's infrastructure, domains, IP addresses, certificate paths, storage paths, station names or credentials.

The product must remain distributable independently of Gatekeeper.

Apply KISS throughout.

---

## 4. Phase A — Distribution and dependency audit

Inspect the authoritative working tree and the accepted native qualification environment.

Identify every component required to build, install and operate the application.

Classify each dependency as:

1. FreeBSD base-system facility.
2. Existing FreeBSD runtime package.
3. Build-only dependency.
4. AzuraCast-BSD packaged component.
5. Mandatory external capability.
6. Optional feature dependency.
7. Development or qualification dependency.
8. Obsolete upstream dependency.

For each component, record:

- Exact qualified version.
- Source and provenance.
- License.
- Build requirements.
- Runtime requirements.
- Native FreeBSD availability.
- Required build options.
- Existing patches.
- Security disposition.
- Package ownership.
- Upgrade compatibility considerations.

Pay particular attention to:

- PHP runtime and required extensions.
- Production Composer dependencies.
- Rust engine and native libraries.
- FFmpeg and codec availability.
- Patched Icecast.
- PostgreSQL.
- Valkey.
- Nginx and PHP-FPM.
- SFTPGo.
- Centrifugo.
- Native lifecycle helper.
- Frontend build artifacts.
- Database migrations.
- Configuration templates.
- Static resources and fallback media.
- Scheduled tasks.
- Log-management facilities.

Identify any dependency currently obtained through a private qualification build that cannot yet be reproduced through native package construction.

Do not assume the stock FreeBSD package configuration is equivalent to the accepted qualification profile.

---

## 5. Phase B — Native package architecture

### 5.1 Distribution model

Use FreeBSD's native package ecosystem.

Investigate the simplest maintainable package structure, with a conventional AzuraCast-BSD application package and separately packaged dependencies where technically justified.

Avoid unnecessary package fragmentation.

A single application package with properly declared dependencies is preferable to a collection of independently versioned packages without a genuine operational requirement.

Evaluate:

- FreeBSD Ports integration.
- A maintainable custom ports overlay.
- Poudriere-based package construction.
- Native pkg manifests.
- Package dependency declarations.
- Configuration-file preservation.
- Package repository metadata.
- Repository signing and trust.

Use the existing FreeBSD Ports and Poudriere conventions wherever appropriate.

Do not invent a parallel package manager or bespoke dependency-resolution framework.

### 5.2 Build-time versus installation-time responsibilities

All application compilation and dependency resolution must occur during package construction.

Production installation must not require:

- Git.
- Rust or Cargo.
- Node.js or npm.
- Composer dependency resolution.
- C or C++ compilers.
- Downloading arbitrary upstream source archives.
- Fetching frontend dependencies.
- Executing remote installation scripts.

The package must contain the required prebuilt runtime artifacts.

Produce and qualify:

- Native Rust engine binary.
- Native lifecycle helper.
- Production PHP application and vendor tree.
- Compiled frontend assets.
- Required configuration templates.
- Native service definitions.
- Database migration resources.
- Static application assets.
- Administrative utilities.
- Required documentation.

Preserve build provenance and exact dependency identities.

### 5.3 Reproducibility

Document:

- Pinned source revisions.
- Ports snapshot.
- Build options.
- Compiler and toolchain versions.
- Dependency lockfiles.
- Package manifests.
- Source archive hashes.
- Binary hashes.
- Package archive hashes.

Demonstrate repeatable package construction from a clean authorized build environment.

Distinguish repeatable construction from byte-for-byte reproducibility. Do not claim the latter unless independently demonstrated.

Record and explain any nondeterministic build metadata.

---

## 6. Phase C — Patched Icecast and native dependency packaging

The accepted Icecast shutdown repair must not be lost during packaging.

Review the existing ports overlay and accepted patch:

`build/patches/icecast-2.5.0-admin-listener-locks.patch`

Preserve the accepted source correction and provenance.

Build the patched Icecast package using an appropriate FreeBSD ports mechanism.

Ensure that:

- Package metadata distinguishes the repaired build appropriately.
- Package upgrades cannot silently substitute an unqualified binary.
- Required patches are applied reproducibly.
- The accepted shutdown regression remains demonstrable.
- The package does not unnecessarily conflict with unrelated system packages.

Review the remaining private native dependency builds, including accepted security corrections.

Do not silently reintroduce vulnerable dependency versions or remove accepted patches.

Run appropriate dependency and vulnerability checks against the actual packaged runtime.

Record any unresolved advisory, backport or version-matching discrepancy explicitly.

---

## 7. Phase D — Filesystem layout and configuration

Adopt conventional FreeBSD installation paths.

Evaluate appropriate locations beneath:

- `/usr/local/bin`
- `/usr/local/sbin`
- `/usr/local/libexec`
- `/usr/local/share`
- `/usr/local/etc`
- `/var/db`
- `/var/run`
- `/var/log`

These are candidate conventions, not permission to scatter application files unnecessarily.

Define a coherent installation layout distinguishing:

| Category | Required treatment |
|---|---|
| Package-owned application files | Read-only to ordinary runtime processes where practical |
| Administrator configuration | Preserved across upgrades |
| Application-managed configuration | Explicit writable ownership |
| Persistent application state | Separate from package-owned files |
| Runtime state | Recreated safely after restart |
| Credentials and private keys | Restrictive permissions |
| Logs | Bounded and independently managed |
| Station media | Administrator-configurable |
| Recordings | Administrator-configurable |
| HLS and temporary staging | Explicit ownership and cleanup policy |

Do not require writable application source directories in production.

Identify any upstream assumption that application code, generated configuration and persistent data share the same writable tree.

Repair only the assumptions necessary for native packaging and safe installed operation.

Preserve M9 storage contracts.

The package must support independent station libraries and shared media libraries without assuming a single storage pool or filesystem.

Do not create, destroy, mount or reconfigure administrator-owned storage automatically.

---

## 8. Phase E — Service identities and permissions

Define the installed service identity model.

Use dedicated, non-interactive service accounts where appropriate.

Do not assume that the development account `anne` or its numeric UID exists in production.

Use FreeBSD package conventions for account creation and ownership.

Verify:

- Trusted service configuration.
- Runtime directory ownership.
- Persistent state ownership.
- Application configuration permissions.
- Credential protection.
- Package-owned executable integrity.
- Native helper permissions.
- Privilege dropping.
- Access to configured station storage.
- Access to required local IPC.

The PHP application must not run as root.

The native lifecycle helper must remain non-setuid.

Do not grant unrestricted sudo or doas permissions.

The installed rc.d entry point must drop privileges before loading application-controlled configuration or invoking the application lifecycle controller.

Review the accepted M10 shared-UID limitation.

Do not claim kernel-enforced isolation between processes running under the same UID.

If stronger isolation is genuinely required for a particular component, document the demonstrated requirement and propose the smallest suitable mechanism.

---

## 9. Phase F — Installed native service integration

Package the accepted M10 lifecycle implementation.

Provide installed access to:

- Native rc.d service definition.
- azuractl administrative utility.
- Required application lifecycle classes.
- Native non-setuid helper.
- Trusted service configuration.

Qualify actual installed operation through FreeBSD's native administrative interfaces.

Demonstrate:

- Service enable and disable.
- Service start, stop and restart.
- Status reporting.
- Correct privilege dropping.
- Deterministic startup ordering.
- Dependency readiness.
- Repeated administrative operations.
- Exactly one active scheduler.
- No duplicate station engines.
- No unintended duplicate workers.
- Correct intentional-stop behaviour.
- Bounded recovery.
- Clean shutdown.
- Runtime-state reconciliation after jail restart.

Qualify actual jail startup and shutdown rather than merely invoking an unprivileged rc.subr test harness.

Preserve M10's single lifecycle ownership model.

Do not introduce a second implementation for packaged operation.

PostgreSQL, Valkey and other operating-system-managed dependencies must retain clear ownership boundaries.

### 9.1 Administrator intervention

Actual package installation, service-account creation, system configuration and jail restart may require administrator privileges.

Do not obtain additional privileges or modify the existing build jail's system configuration without explicit authorization.

When a privileged operation is required:

- Stop at the appropriate intervention gate.
- Provide the exact command or batch.
- Explain its purpose.
- Identify affected files and services.
- State the expected result.
- Provide the recovery or reversal procedure.

Use a separate disposable installation qualification jail where practical.

Do not install the application into Gatekeeper's production host or existing infrastructure jails.

---

## 10. Phase G — Initial installation and application setup

Implement a coherent first-installation workflow.

Use the existing AzuraCast web-based setup and configuration facilities wherever practical.

Do not replace a functional upstream setup mechanism merely to create a FreeBSD-specific interface.

The administrator must be able to configure:

- Application site name.
- Canonical public URL.
- Administrative account.
- PostgreSQL connection.
- Required cache or messaging connection.
- Timezone.
- Application storage.
- Station storage locations.
- Web-serving configuration.
- TLS or trusted reverse-proxy configuration.
- SFTP service configuration.
- Appropriate operational defaults.

Do not embed deployment-specific values into the package.

### 10.1 Installation state

Distinguish:

- Package installed.
- Configuration incomplete.
- Database unavailable.
- Database uninitialized.
- Schema migration required.
- Initial administrator setup pending.
- Application operational.

A successful pkg installation must not falsely imply that AzuraCast is operational.

Initial setup must be safely repeatable where applicable.

Interrupted initialization must not leave the administrator permanently locked out.

Prevent unintended reinitialization of an existing configured installation.

### 10.2 Administrative account recovery

Provide a documented, narrowly scoped administrative recovery mechanism.

Support recovery from:

- Forgotten administrator credentials.
- Incorrect public URL.
- Incorrect reverse-proxy configuration.
- Invalid TLS configuration.
- Interrupted initial setup.
- Temporarily unavailable dependencies.

Do not introduce unauthenticated remote recovery endpoints.

Do not bypass M6 authentication, authorization or two-factor authentication protections.

Recovery must require appropriate local administrative authority and produce an auditable result.

---

## 11. Phase H — PostgreSQL installation and migration

Retain PostgreSQL as the sole production database architecture.

Support both:

- An appropriately configured local PostgreSQL instance.
- An administrator-provided external PostgreSQL instance.

Do not assume that the database must reside inside the application jail.

The application package must not initialize, replace or destroy an existing PostgreSQL cluster.

Define the required:

- Database role.
- Database ownership.
- Schema permissions.
- Connection settings.
- Authentication.
- TLS support where applicable.
- Migration privileges.
- Backup and restore procedures.

Separate database administration from ordinary application runtime privileges where practical.

Qualify:

- Fresh database initialization.
- Initial schema migration.
- Repeated initialization attempts.
- Existing-schema detection.
- Interrupted migration handling.
- Upgrade migrations.
- Database backup and restore.
- Recovery after failed initialization.

Do not reintroduce MySQL or MariaDB compatibility paths into the production database workflow.

Do not access the administrator's production PostgreSQL jail.

Use disposable qualification databases.

---

## 12. Phase I — Mandatory SFTP capability

SFTP is a mandatory production capability.

Bulk media ingestion and library management are essential radio broadcasting workflows.

Retain SFTPGo unless a demonstrated technical limitation justifies an alternative.

Do not substitute unrestricted system SSH accounts for application-managed SFTP users.

### 12.1 Native packaging and lifecycle

Provide a qualified native FreeBSD SFTPGo package or a properly declared native package dependency.

Inspect the actual upstream AzuraCast integration and supported SFTPGo version.

Preserve:

- Application-managed user credentials.
- Station-specific access.
- Configurable storage mappings.
- Existing application administration.
- Native lifecycle integration.
- Relevant authentication and authorization boundaries.

Integrate SFTPGo into the accepted azuractl ownership architecture without creating competing process managers.

Support administrator-controlled enablement and disablement.

Mandatory capability does not mean mandatory listener exposure.

An administrator must be able to disable SFTP when it is not required.

### 12.2 Authentication and authorization

Qualify the supported upstream authentication mechanisms, including password and SSH public-key authentication.

Verify:

- Credential creation.
- Credential modification.
- Credential revocation.
- Independent station credentials.
- Shared-library permissions.
- Cross-station access denial.
- Path traversal rejection.
- Symlink and storage-root boundary enforcement.
- No interactive shell access.
- Appropriate SSH host-key generation and persistence.
- Restrictive host-key permissions.

Do not expose station media through unrestricted system accounts.

Do not introduce hardcoded upload credentials or host keys.

### 12.3 Bulk media ingestion

Exercise actual SFTP clients against the installed native service.

Demonstrate:

- Recursive directory uploads.
- Multiple-file transfers.
- Large-file transfers within bounded disposable fixtures.
- Directory creation and permitted file management.
- Interrupted transfers.
- Resumed transfers.
- Concurrent uploads.
- Completed-file catalogue discovery.
- Independent station libraries.
- Authorized shared media libraries.

Inspect the actual semantics of partial uploads.

Incomplete files must not be mistaken for completed playable media.

Where upstream SFTP behaviour does not provide complete-file publication, establish a compatible staging or completion contract without weakening accepted M9 safeguards.

Do not silently break legitimate resumable uploads.

### 12.4 Storage protection

Verify that SFTP operations preserve declared mount protection.

When a configured storage mount is unavailable:

- Reject inappropriate access.
- Do not create a replacement media library in the underlying directory.
- Preserve catalogue and playlist identities.
- Avoid unintended writes to the jail's root filesystem.
- Report actionable diagnostics.

Use the existing disposable local, quota-limited and network-mounted fixtures where appropriate and authorized.

Do not exhaust Vault's capacity or interrupt its global NFS service.

### 12.5 SFTP qualification gate

A successful package installation or listening socket is not sufficient.

Actual authenticated uploads, access denial, transfer recovery and catalogue integration must be demonstrated.

If a complete SFTP capability cannot be qualified, report the exact blocker and stop at the M11 review gate.

Do not classify SFTP as dispensable to obtain milestone acceptance.

---

## 13. Phase J — Centrifugo disposition

Inspect the existing Centrifugo integration.

Determine its actual responsibilities in:

- Now-playing updates.
- Application real-time events.
- Web interface behaviour.
- API delivery.
- Station administration.

Establish whether the existing native application paths require it for full upstream feature parity.

If retained:

- Provide native package integration.
- Define configuration and credentials.
- Integrate lifecycle management.
- Preserve authenticated access.
- Document its failure domain.
- Qualify its actual native runtime behaviour within the authorized scope.

Do not silently remove real-time application functionality.

Do not introduce an alternative messaging architecture merely to eliminate a dependency.

If feature-specific qualification belongs in M12, retain an explicit release-candidate gate and accurately document the installed package's current capability.

SFTP and Centrifugo must not be treated as interchangeable architectural questions.

---

## 14. Phase K — Network exposure, TLS and reverse proxies

Support both:

1. Direct application TLS termination.
2. Deployment behind a trusted reverse proxy.

Preserve the existing configurable canonical public URL and trusted-proxy controls.

Qualify:

- HTTP operation where explicitly configured.
- Direct HTTPS.
- Trusted reverse-proxy operation.
- Correct public URL generation.
- Secure cookies.
- Authentication and session continuity.
- Password-reset URL generation.
- Administrative access.
- Station listening URLs.
- MP3, Ogg Vorbis, AAC and HLS delivery.
- IPv4 and IPv6 listener configuration.

Support administrator-provided certificates and private keys.

Do not require a specific certificate authority, Cloudflare, ACME provider or DNS service.

Do not overwrite administrator-owned certificate material.

Do not automatically expose internal administrative, database, cache or control listeners to the public internet.

SFTP requires its own SSH transport configuration and host keys. Do not confuse HTTPS certificate configuration with SFTP authentication.

Document the actual required and optional listener ports and their purposes.

Leave firewall configuration under administrator control.

---

## 15. Phase L — Logging and operational limits

Implement installed operational logging using appropriate FreeBSD conventions.

Review:

- Application logs.
- PHP-FPM logs.
- Nginx logs.
- Icecast logs.
- Rust engine logs.
- Worker and scheduler logs.
- SFTPGo logs.
- Centrifugo logs, if retained.
- Native lifecycle diagnostics.

Use native syslog and newsyslog facilities where appropriate.

Define:

- Log ownership.
- File permissions.
- Rotation policy.
- Retention.
- Compression.
- Reopening behaviour.
- Handling of services that cannot safely reopen logs.

Qualify actual rotation.

Do not assume that renaming a log file causes a running process to reopen it.

Do not unnecessarily interrupt broadcasting merely to rotate logs.

Ensure repeated service failures cannot produce unbounded log growth.

Document appropriate FreeBSD operational limits, including:

- File descriptors.
- Process limits.
- Runtime directory capacity.
- Temporary staging capacity.
- Log storage.
- Database connections.
- Worker counts.

Do not impose arbitrary production resource limits without evidence.

Carry forward the unresolved full-buffer decoded PCM memory concern.

---

## 16. Phase M — Upgrades, rollback and recovery

Design an explicit native upgrade workflow.

A package upgrade must preserve:

- Administrator configuration.
- Application identity.
- Station identities.
- User accounts.
- Station credentials.
- Media libraries.
- Playlists.
- Playback history.
- Storage definitions.
- SFTP credentials.
- SSH host keys.
- TLS material.
- Persistent application state.

Do not overwrite administrator-modified configuration silently.

Use appropriate package configuration-file conventions.

### 16.1 Upgrade preflight

Before an application upgrade or schema migration, establish:

- Installed version.
- Target version.
- Required dependency versions.
- Configuration compatibility.
- Database availability.
- Migration requirements.
- Required free capacity.
- Backup requirements.
- Expected service interruption.

Reject unsupported upgrade paths with actionable diagnostics.

### 16.2 Migration and activation

Distinguish package installation from application activation.

Use explicit, documented migration and activation steps where required.

Do not perform destructive or irreversible database migrations silently inside package installation scripts.

Coordinate service shutdown, package replacement, schema migration and restart through the accepted native lifecycle architecture.

Validate configuration before activating the upgraded application.

Prevent mixed incompatible application and schema versions from serving ordinary requests.

### 16.3 Rollback

A binary downgrade is not necessarily a valid database rollback.

Document separately:

- Package rollback.
- Configuration rollback.
- Database restoration.
- Persistent state restoration.
- Recovery after interrupted activation.

Where a migration cannot be reversed safely, require an appropriate database backup and restore procedure.

ZFS snapshots may be supported as an administrator-selected recovery mechanism, but must not be the only supported recovery path.

The application must remain recoverable on non-ZFS filesystems.

### 16.4 Qualification

Construct controlled package revisions sufficient to exercise the upgrade workflow.

Demonstrate:

- Installation of the initial package.
- Installation of a subsequent compatible package.
- Configuration preservation.
- Database migration.
- Station identity preservation.
- SFTP credential and host-key preservation.
- Actual broadcasting after upgrade.
- Failed activation.
- Documented rollback or restoration.
- Recovery after an interrupted upgrade.

Do not claim compatibility with every historical upstream AzuraCast release unless specifically qualified.

---

## 17. Phase N — Package removal and data preservation

Provide predictable package removal behaviour.

Removing AzuraCast-BSD must not silently destroy:

- PostgreSQL databases.
- Station media.
- Recordings.
- Application configuration.
- Credentials.
- Persistent state.
- Administrator-owned certificates.
- SFTP host keys.
- External storage contents.

Distinguish ordinary package removal from an explicit destructive purge.

Any purge mechanism must be separately authorized, narrowly scoped and clearly documented.

Do not recursively delete administrator-configurable storage roots.

Qualify package removal and reinstall using disposable data.

Verify that the administrator can reinstall the application and recover retained state.

---

## 18. Phase O — Installed native qualification

Perform focused qualification against actual installed packages.

The final installation qualification must not execute application components from the development source checkout.

Use a clean disposable FreeBSD jail and an explicitly controlled package repository.

The installed environment must not depend on private build-cache paths or development-only tools.

### 18.1 Clean installation

Demonstrate:

- Native package repository consumption.
- Dependency installation.
- Package ownership and manifests.
- Service-account creation.
- Configuration initialization.
- Database initialization.
- Initial administrator setup.
- Native service enablement.
- Actual jail startup.
- Authenticated application readiness.
- No Supervisor production runtime.
- No production compilation or dependency resolution.

### 18.2 Installed broadcasting

Operate at least two independent stations.

Use actual decoded listeners.

Demonstrate:

- MP3.
- Ogg Vorbis.
- AAC.
- AAC HLS.
- Independent station audio.
- Application scheduling.
- Station management.
- Durable playback history.
- Native restart and recovery.
- Correct shutdown.

### 18.3 Installed SFTP

Complete the mandatory SFTP qualification described in Phase I.

Include actual bulk uploads and catalogue discovery through the installed application.

### 18.4 Operational recovery

Demonstrate:

- Missing dependency handling.
- Invalid configuration rejection.
- Native service recovery.
- Jail restart.
- Log rotation.
- Configuration preservation.
- Package upgrade.
- Failed activation recovery.
- Backup and restoration.
- Package removal and reinstall.

### 18.5 Accepted regression controls

Run relevant M1–M10 controls.

Preserve original assertions.

Distinguish:

- Historical accepted evidence.
- Earlier M11 candidate evidence.
- Final exact-source evidence.
- Actual installed-package evidence.

Do not substitute development-tree qualification for installed-package qualification.

Investigate and disposition failed controls transparently.

---

## 19. Explicit exclusions

M11 does not authorize:

- Lua embedding or implementation.
- Liquidsoap language compatibility work.
- Audio graph redesign.
- Native live recording implementation.
- Broad decoded PCM memory redesign.
- Unrelated application feature development.
- Production deployment.
- Physical NAS outage testing.
- Global NFS interruption.
- Destructive testing outside dedicated fixtures.
- Unapproved privileged operations.
- Extended endurance qualification.
- Git push.

M12 and subsequent explicitly authorized feature-completion work will address outstanding application and audio functionality.

The final seven-day uninterrupted endurance qualification remains deferred until the feature-complete release candidate is frozen.

---

## 20. Required deliverables

Produce:

1. Native distribution and dependency audit.
2. Package architecture and ownership document.
3. Reproducible FreeBSD ports overlay or equivalent native package definitions.
4. Patched Icecast package.
5. Native AzuraCast-BSD package artifacts.
6. Package manifests, dependency metadata and hashes.
7. Installed filesystem layout and permissions specification.
8. Native service installation and boot integration.
9. Initial configuration and administrator recovery documentation.
10. PostgreSQL installation and migration procedures.
11. Mandatory SFTP packaging and functional qualification.
12. Centrifugo architectural disposition.
13. TLS and reverse-proxy configuration documentation.
14. Native logging and rotation configuration.
15. Upgrade, backup, rollback and recovery procedures.
16. Package removal and reinstall procedures.
17. Actual installed native qualification harnesses and evidence.
18. Relevant accepted regression results.
19. Security and dependency audit results.
20. Updated outstanding engineering and qualification obligations.
21. Final M11 review.
22. Previewed and SHA-256-verified Windows synchronization receipt.

Maintain the established audit structure and evidence conventions.

Document observed failures, implementation repairs and qualification corrections transparently.

---

## 21. Acceptance criteria

M11 is eligible for acceptance when:

- AzuraCast-BSD can be installed using native FreeBSD packages.
- Production installation requires no source checkout or application compilation.
- Runtime dependencies are declared and reproducibly constructed.
- Accepted native dependency repairs remain preserved.
- Installed configuration and persistent state have explicit ownership boundaries.
- Actual native rc.d startup and privilege dropping are qualified.
- The installed application operates without Supervisor.
- Actual two-station four-format broadcasting passes.
- Mandatory SFTP capability is packaged and functionally qualified.
- Initial configuration and administrative recovery are demonstrated.
- Native logging and rotation are qualified.
- Package upgrades preserve configuration and persistent state.
- Failed activation and rollback or restoration are demonstrated.
- Package removal does not destroy administrator-owned data.
- Relevant accepted M1–M10 controls remain intact.
- Remaining limitations are explicitly documented.
- Authoritative FreeBSD commits and receiving Windows synchronization are verified.

Do not confuse M11 acceptance with production readiness.

---

## 22. Execution and review gate

Proceed in small, coherent engineering phases.

Begin with the dependency and distribution audit.

Inspect the actual accepted M10 implementation and native dependency profile before committing to package architecture.

Prefer existing FreeBSD facilities over custom infrastructure.

If Poudriere access, package construction, jail provisioning or installed qualification requires administrator intervention, stop and provide a precise intervention request.

Do not invent infrastructure requirements to accommodate an implementation.

At completion:

- Stop disposable qualification services.
- Preserve installed-package evidence.
- Report exact implementation and evidence revisions.
- Record package versions and hashes.
- Preview and verify Windows synchronization.
- Provide the complete M11 review.
- Stop at the M11 review gate.

Do not begin M12, Lua implementation or production deployment without explicit authorization.

---

**Gig authorized.**

Native packages. Native services. Mandatory SFTP. Predictable installation. Recoverable upgrades. Administrator-owned data remains administrator-owned.

No production compilation. No unnecessary dependencies. No unnecessary privilege.

KISS, Jackie.

No Konpeki Plaza engineering.