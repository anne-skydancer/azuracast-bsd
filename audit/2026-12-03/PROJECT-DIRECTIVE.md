# AzuraCast-BSD
## Project Vision, Technical Architecture, Engineering Requirements and Development Directive

---

## 1. Project vision

Develop a production-quality, native FreeBSD implementation of AzuraCast, retaining the functionality, usability and administrative capabilities of upstream AzuraCast while replacing architectural components that are unsuitable, inefficient or unnecessarily complex for a modern native BSD deployment.

This project is not merely an exercise in making the Linux distribution of AzuraCast operate on FreeBSD through compatibility mechanisms. It is an opportunity to develop a cleaner, more efficient, reliable and maintainable native broadcasting platform.

AzuraCast-BSD must remain a general-purpose radio broadcasting and station management platform.

It must be independent of any particular:

- Organization.
- Radio station.
- Domain name.
- Hosting provider.
- DNS provider.
- Certificate authority.
- Network topology.
- Server hostname.
- IP address.
- Storage layout.
- Production installation.

The resulting software must be suitable for distribution to other FreeBSD administrators.

The application must not contain assumptions specific to the infrastructure on which it is developed or initially deployed.

---

## 2. Fundamental engineering principles

The following principles govern the entire project:

- Follow the KISS principle.
- Prefer native implementations over compatibility layers.
- Use maintained, established FOSS components wherever appropriate.
- Avoid unnecessary dependencies, abstraction layers and background services.
- Preserve upstream functionality wherever it remains relevant to the supported scope.
- Do not introduce features merely because they are technically possible.
- Optimize based on measurements rather than assumptions.
- Implement and validate one coherent subsystem at a time.
- Preserve functioning code throughout development.
- Treat security, reliability, performance and maintainability as fundamental design requirements.
- Prefer straightforward solutions over unnecessarily sophisticated alternatives.
- Avoid speculative engineering and premature optimization.
- Do not introduce proprietary production dependencies.

Architectural complexity must justify its existence.

A solution that requires fewer components, consumes fewer resources and is easier to maintain is preferable when it provides equivalent functionality and reliability.

Do not confuse architectural sophistication with engineering quality.

---

## 3. Separation of product, development and deployment

Maintain a strict distinction between three independent concerns.

### 3.1 Product architecture

Defines the software itself, its supported functionality, runtime dependencies, configuration interfaces, security model and installation requirements.

Product architecture must be portable across suitable FreeBSD installations.

### 3.2 Development environment

Defines the tools and infrastructure currently available to developers for editing, compiling, testing and qualifying the software.

Development-specific paths, hostnames, SSH aliases and build mechanisms must not become production application requirements.

### 3.3 Production deployment

Defines the administrator's chosen network, storage, domain, certificates, reverse proxy, firewall, DNS provider and infrastructure.

These are administrator-controlled deployment decisions.

They must not become application constants or mandatory external dependencies.

### 3.4 Prohibition on deployment-specific hardcoding

Do not hardcode deployment-specific values into:

- Application source code.
- Audio engine source code.
- Installation scripts.
- Package definitions.
- Configuration defaults.
- Configuration templates.
- Database seeds.
- Database migrations.
- Frontend assets.
- Generated URLs.
- Service definitions.
- Certificate configuration.
- Production documentation examples presented as mandatory settings.

This prohibition includes hostnames, domain names, IP addresses, organization names, station names, administrator identities, certificate paths specific to a particular installation, storage mountpoints and infrastructure credentials.

Standard FreeBSD filesystem conventions and documented, configurable installation defaults are acceptable.

Deployment-specific values must be supplied by the administrator through established application configuration, installation configuration or service configuration.

Where upstream AzuraCast already provides a configuration mechanism, preserve and reuse it.

Do not create a second configuration mechanism merely to accommodate a particular deployment.

---

## 4. Upstream compatibility and functional parity

Upstream AzuraCast is the functional reference for this project.

The objective is to preserve the established AzuraCast user experience and administrative capabilities while improving or replacing the underlying implementation where justified.

Preserve, within the explicitly supported project scope:

- Administrative interface.
- Station management.
- Media library management.
- Playlist creation and scheduling.
- Automated broadcasting.
- Live broadcasting.
- Listener-facing station pages.
- User authentication and permissions.
- Station-specific configuration.
- Public API functionality.
- Now-playing information.
- Listener statistics and reporting.
- Webhooks and supported integrations.
- Custom branding.
- Website identity and public URL configuration.
- Backup and restoration functionality.

Do not remove upstream functionality without documenting the reason and obtaining approval, except where that functionality directly depends on a component explicitly excluded by this brief.

The upstream reference version must be identified precisely and recorded in the project documentation.

Review the repository's existing upstream reference branch, parity documentation and completed milestones before selecting or changing the baseline.

Do not silently rebase the project onto a different upstream release.

Do not claim functional parity without evidence.

---

## 5. Target product architecture

### 5.1 Operating system

The production target is native FreeBSD.

The current development and qualification environment uses FreeBSD 15.1 on amd64.

Do not unnecessarily restrict the application to a particular FreeBSD patch level, hardware vendor or individual server.

Document the actual supported FreeBSD versions and architectures based on tested compatibility.

### 5.2 Integrated installation model

The primary supported production installation is an integrated, self-contained application stack suitable for operation within a dedicated FreeBSD VNET jail.

The application should also avoid unnecessary dependence on jail-specific behavior where ordinary native FreeBSD operation is sufficient.

The intended production stack consists of:

| Component | Implementation |
|---|---|
| Operating system | Native FreeBSD |
| Application isolation | Compatible with FreeBSD VNET jails |
| Web server | nginx |
| Web application | AzuraCast-derived application |
| Application runtime | Native PHP and required extensions |
| Database | PostgreSQL |
| Audio engine | Native Rust |
| Streaming server | Icecast |
| HTTP streaming | HLS |
| Service management | Native FreeBSD rc.d |
| Package distribution | FreeBSD pkg |
| Package construction | FreeBSD ports and Poudriere-compatible tooling |

Redis or Valkey may be retained if a demonstrated application requirement justifies their presence.

Audit their actual upstream usage before deciding whether they are necessary, replaceable or removable.

Do not remove a required caching, synchronization, session or queueing mechanism merely to reduce the dependency count.

### 5.3 Self-contained database

PostgreSQL must be part of the primary integrated installation model.

The application must not require a separate infrastructure database server.

The database connection configuration must nevertheless remain configurable rather than being embedded in application source code.

### 5.4 Filesystem independence

The application must support persistent storage on ordinary FreeBSD filesystems.

ZFS-backed storage and nullfs-mounted datasets are supported deployment arrangements, not mandatory application dependencies.

Do not require ZFS-specific operations for ordinary application functionality.

Optional ZFS-aware backup or deployment tooling may be considered separately if justified.

### 5.5 Explicit production exclusions

The following are excluded from the intended production architecture:

- Docker.
- Container orchestration systems.
- Linuxulator.
- Linux virtual machines.
- Liquidsoap as a production dependency.
- SHOUTcast.
- MariaDB.
- MySQL.
- Proprietary runtime components.
- Compilation of application components on the production server.
- Production deployment through Git checkouts.
- Production dependency resolution through development-oriented package managers.

Liquidsoap and Linux-based upstream installations may be used in isolated development or benchmarking environments as reference implementations.

The exclusions apply to the production runtime, not to legitimate comparative research or migration tooling.

---

## 6. Website identity, branding and public URL configuration

### 6.1 Preserve existing administrative functionality

AzuraCast already provides administrative configuration for the instance's website identity.

Preserve and reuse the existing upstream configuration mechanisms for:

- Website name.
- Public hostname and base URL.
- Instance branding.
- Station names.
- Station descriptions.
- Station-specific artwork and branding.
- Public station pages.
- Other existing appearance and identity settings.

Do not replace working administrative configuration with source-level constants or installer-specific settings.

Do not introduce a separate branding mechanism where upstream AzuraCast already provides equivalent functionality.

### 6.2 Deployment independence

All deployment-specific identities must be supplied by the administrator.

No particular hostname, domain, organization, website name or station name is required by AzuraCast-BSD.

Preserve the distinction between:

- The identity of the AzuraCast installation.
- The identity of each individual station.
- The public URL through which the installation is accessed.
- Internal network addresses used by application components.

These are separate concepts and must not be conflated.

### 6.3 Public URL propagation

The configured public base URL must be respected throughout the application, including:

- Generated stream URLs.
- Public playlists.
- HLS playlists.
- API responses.
- Authentication redirects.
- Public station pages.
- Webhook payloads where applicable.
- Embedded players.
- Absolute asset URLs.
- Administrative interface navigation.

Changes to the configured public URL must propagate correctly without requiring source modifications, recompilation or reinstallation.

Audit the existing upstream configuration before introducing new settings.

Reuse established settings wherever possible.

### 6.4 Administrative accessibility

Changes to website identity, public URL or TLS configuration must not unnecessarily render the administrative interface inaccessible.

Provide clear configuration validation and a practical administrative recovery mechanism.

Preserve existing upstream recovery mechanisms wherever suitable.

---

## 7. Networking, TLS and reverse-proxy compatibility

### 7.1 General networking requirements

AzuraCast-BSD must support deployment on:

- Private networks.
- Public networks.
- IPv4 networks.
- IPv6 networks.
- Dual-stack networks.
- Networks using an external reverse proxy.

Do not assume that the application directly owns a public IP address.

Do not assume the presence of a particular firewall, DNS provider, CDN or reverse-proxy implementation.

Internal service addresses and listening ports must be configurable where appropriate.

### 7.2 Reverse-proxy compatibility

The application must operate correctly behind an appropriately configured external reverse proxy.

It must correctly handle:

- External HTTPS URLs.
- Trusted reverse-proxy headers.
- Secure cookies.
- Authentication and session management.
- WebSocket connections where required.
- Client IP address handling.
- Public stream and playlist URLs.
- HLS delivery.
- Correct generation of absolute URLs.
- Administrative interface accessibility.

Trust forwarded headers only from explicitly trusted proxies.

Do not blindly trust client-supplied forwarding headers.

Do not require a particular commercial reverse-proxy or CDN provider.

### 7.3 TLS configuration

Support application-managed TLS where appropriate.

Also support deployment where TLS is terminated by an external reverse proxy.

The application must not require redundant internal TLS termination when operating behind a correctly configured trusted reverse proxy, unless the administrator explicitly requires encryption between infrastructure components.

Certificate authorities, certificate files, private keys and trust arrangements must remain administrator-configurable.

Particular attention must be given to:

- Redirect loops.
- Incorrect HTTP-to-HTTPS redirection.
- Incorrect public URL generation.
- Secure cookie behavior.
- Authentication failures caused by incorrect scheme detection.
- Administrative lockout after certificate or hostname changes.
- Certificate renewal.
- Certificate replacement.
- Configuration rollback.

Configuration changes affecting administrative access must be validated before activation where practical.

### 7.4 Streaming network requirements

Public website traffic, listener traffic and live DJ source connections are distinct networking requirements.

Investigate the actual requirements for:

- Icecast listener connections.
- Live DJ source connections.
- HLS playlist and segment delivery.
- WebSocket connections.
- Long-lived HTTP connections.
- Stream metadata.
- Connection timeouts.
- Proxy buffering.
- Bandwidth requirements.
- Authentication.
- TLS support.

Do not assume that all streaming protocols or persistent connections can traverse every HTTP reverse proxy or CDN.

Icecast is part of the integrated AzuraCast-BSD installation.

Do not require separate public exposure of internal streaming services where equivalent functionality can be provided through a suitable integrated endpoint.

Any additional external source or listener endpoint must be explicitly justified, documented and secured.

The administrator determines the final network topology, public addresses, firewall policy, certificates and ingress arrangements.

The application must provide the necessary configuration capabilities without attempting to administer unrelated network infrastructure.

---

## 8. Native Rust audio engine

### 8.1 Objective

The native Rust audio engine is a central component of AzuraCast-BSD.

Its objective is to replace Liquidsoap within the supported AzuraCast functionality with an efficient, reliable and maintainable native audio engine.

The objective is not to reproduce every feature of Liquidsoap as a general-purpose multimedia programming environment.

The engine should be designed specifically around the requirements of automated radio broadcasting.

The existing Rust implementation must first undergo a serious technical, mathematical and computational audit.

Preserve functioning components wherever technically appropriate.

Do not undertake a wholesale rewrite without demonstrating its necessity.

### 8.2 Functional reference

Use the Liquidsoap version actually employed by the selected upstream AzuraCast release as the functional and performance reference.

An obsolete FreeBSD Liquidsoap port is not an appropriate comparison baseline.

Identify:

- Exact upstream AzuraCast version.
- Exact Liquidsoap version.
- Relevant upstream Liquidsoap configuration.
- Audio processing behavior.
- Station scheduling behavior.
- Live source behavior.
- Encoder configuration.
- Output architecture.
- Metadata handling.
- Failure and recovery semantics.

Compare equivalent functionality and workloads.

### 8.3 Functional requirements

The native engine must support:

- Continuous automated radio broadcasting.
- Multiple independent radio stations.
- Playlist scheduling and rotation.
- Track requests.
- Live DJ input.
- Live source switching.
- Automatic fallback to AutoDJ.
- Crossfading and transitions.
- Loudness normalization.
- ReplayGain where applicable.
- Metadata propagation.
- Station jingles.
- Scheduled interruptions.
- Multiple output formats.
- Multiple output bitrates.
- Icecast source connections.
- HLS generation.
- Automatic reconnection.
- Failure recovery.
- Graceful shutdown.
- Reliable unattended operation.

The engine must maintain continuous broadcasting wherever technically possible, including during source transitions and recoverable output failures.

### 8.4 Supported output formats

The production broadcast output scope is deliberately restricted to:

- MP3.
- AAC.
- Ogg Vorbis.
- HLS, using AAC as the baseline audio format.

SHOUTcast is excluded entirely.

Opus and FLAC are not required as broadcast output formats.

Input decoding support for Opus, FLAC and other existing media formats may be retained where useful for music libraries.

Distinguish clearly between:

- Supported input formats.
- Internal PCM representation.
- Supported broadcast encoding formats.
- Container formats.
- Streaming transport protocols.

Do not conflate codecs, containers and transport protocols.

### 8.5 Existing implementation audit

The repository already contains a native Rust audio engine.

Earlier examination identified implementation areas including:

- Audio decoding.
- Audio processing.
- Crossfading.
- AutoDJ.
- Media preparation.
- Loudness processing.
- Station pipelines.
- Live source handling.
- Output handling.
- HLS.
- Metadata.
- Queue management.
- Application control.
- Feedback and callbacks.

Previously identified architectural characteristics included:

- Whole-track decoding or preparation in parts of the AutoDJ pipeline.
- Incremental decoding in live input paths.
- A shared stream-clock mechanism.
- FFmpeg subprocess-based encoding.
- Independent encoding processes for output configurations.
- Icecast source connections.
- FFmpeg-based HLS generation.

These observations are historical findings, not assertions about the current branch.

Verify whether subsequent development has changed them.

Establish the current implementation before proposing replacements.

---

## 9. Audio processing architecture

### 9.1 Data-plane design

Investigate and develop an architecture based on:

- Incremental audio decoding.
- Bounded audio buffers.
- Explicit sample-clock semantics.
- Predictable real-time scheduling.
- Native digital signal processing.
- Efficient resampling.
- Controlled memory allocation.
- Shared encoding where output configurations permit it.
- Independent output queues.
- Output-specific backpressure handling.
- Output-specific reconnection handling.
- Isolation of failed or slow outputs.
- Deterministic metadata transitions.
- Graceful source switching.

Avoid loading entire tracks into memory unless a demonstrated processing requirement justifies doing so.

A slow network connection, failed Icecast endpoint or HLS writer must not unnecessarily interrupt other station outputs.

### 9.2 Audio clock and scheduling

The audio engine must maintain an explicit and coherent relationship between:

- Audio sample position.
- Sample rate.
- Elapsed playback time.
- Monotonic system time.
- Output pacing.
- Source transitions.
- Buffer occupancy.
- Encoder timing.
- HLS segment boundaries.
- Metadata timing.

Investigate the current clock implementation and establish whether it provides sufficient accuracy and stability.

Establish a mathematical model for audio progression and scheduling where necessary.

Distinguish sample-domain timing from wall-clock scheduling.

Avoid relying on wall-clock time for continuous audio pacing where a monotonic or sample-based mechanism is more appropriate.

The engine must behave predictably under scheduling delays, transient CPU contention and network backpressure.

Define acceptable behavior when the engine falls behind its intended playback schedule.

Do not claim hard real-time guarantees unless they can actually be established on the target operating system.

### 9.3 Incremental decoding and preparation

Investigate the replacement of unnecessary whole-track decoding with incremental processing.

Preserve audio quality and functional behavior.

Track preparation should perform only the work necessary to support:

- Media validation.
- Metadata extraction.
- Loudness analysis.
- ReplayGain.
- Transition preparation.
- Required decoding initialization.
- Other demonstrated station requirements.

Investigate caching of expensive analysis results where appropriate.

Avoid repeatedly performing identical media analysis during normal broadcasting.

Cache invalidation must account for changes to media content and relevant processing parameters.

### 9.4 Native DSP

Investigate suitable native implementations for:

- Gain adjustment.
- Mixing.
- Crossfading.
- Resampling.
- Channel conversion.
- Loudness normalization.
- Limiting where required.
- Other processing already required by upstream functionality.

Use maintained libraries where they provide a reliable, efficient solution.

Do not reimplement established signal-processing algorithms without justification.

Where applicable, evaluate recognized audio-processing standards, including ITU-R BS.1770 and EBU R128.

SIMD, multicore processing and other optimizations should be introduced where measurements demonstrate a meaningful benefit.

### 9.5 Encoder architecture

Investigate the suitability of native in-process codec libraries against the existing FFmpeg subprocess architecture.

Potential areas of investigation include:

- MP3 encoding through suitable maintained FOSS libraries.
- AAC encoding through appropriately licensed implementations.
- Ogg Vorbis encoding.
- Shared encoder instances for identical output configurations.
- Encoder lifecycle management.
- Incremental encoding.
- Metadata handling.
- Output-specific transport handling.

Evaluate candidate implementations according to:

- CPU consumption.
- Memory consumption.
- Audio quality.
- Encoding latency.
- Reliability.
- FreeBSD compatibility.
- Licensing.
- Maintainability.
- Security.
- Packaging requirements.

Do not select a codec implementation solely because it is theoretically faster.

Do not introduce a proprietary or incompatible dependency.

FFmpeg may remain appropriate for particular operations if the evidence supports its retention.

The use of maintained native libraries through appropriate Rust bindings is not inherently prohibited. Evaluate the safety, licensing and maintenance implications of each dependency.

### 9.6 Shared encoding

Where multiple outputs use identical encoding parameters, investigate encoding the audio once and distributing the resulting encoded data to the appropriate consumers.

Encoding equivalence must account for relevant parameters, including:

- Codec.
- Bitrate.
- Sample rate.
- Channel configuration.
- Encoder settings.
- Framing requirements.
- Metadata behavior.
- Container requirements.

Do not share an encoder between incompatible output configurations.

Investigate whether HLS and Icecast outputs can share encoded audio frames where their respective framing and transport requirements permit it.

Distinguish shared encoding from shared transport.

Each output must retain independent connection management and failure handling.

### 9.7 Failure isolation

The failure of one output must not unnecessarily interrupt other outputs.

Define and test behavior for:

- Disconnected Icecast endpoints.
- Slow listeners or downstream consumers.
- Encoder failures.
- HLS storage failures.
- Full output queues.
- Network interruptions.
- Live DJ disconnections.
- Unavailable media files.
- Missing media storage.
- Temporary database failures.
- Unexpected process termination.

Queues must be bounded.

Recovery behavior must be explicit and predictable.

Do not permit uncontrolled memory growth during output failures.

### 9.8 Station isolation

Multiple stations must be able to operate independently.

Investigate the appropriate isolation model for station processing, resource ownership and failure recovery.

A configuration error or recoverable processing failure affecting one station must not unnecessarily interrupt other stations.

Do not introduce a separate operating-system process for every processing component unless justified by reliability, performance or security requirements.

---

## 10. Audio graph, configuration and scripting

### 10.1 Separation of responsibilities

Separate the audio processing data plane from the configuration and scripting control plane.

The real-time audio processing path must not depend on unpredictable script execution.

Investigate a typed, validated audio processing graph or intermediate representation that describes the station's processing pipeline independently of its external scripting language.

The graph should represent the relationships between:

- Audio sources.
- Playlist sources.
- Live inputs.
- Source selection.
- Fallback mechanisms.
- Processing stages.
- Mixing.
- Transitions.
- Encoders.
- Output transports.
- Metadata events.

The graph should be validated before activation.

Invalid configurations should be rejected with actionable diagnostics.

Configuration changes should preserve broadcasting continuity wherever practical.

### 10.2 Scripting language selection

The scripting language has not yet been selected.

Do not commit to Lua, Python, JavaScript, Rhai or another language without evaluating:

- Expressiveness.
- Sandboxing.
- Runtime overhead.
- Native FreeBSD compatibility.
- Rust integration.
- Security.
- Maintainability.
- Packaging complexity.
- Suitability for AzuraCast station configuration.
- Suitability for custom processing graphs.
- Error reporting.
- Deterministic behavior.

The chosen scripting mechanism must not introduce unnecessary complexity.

Do not introduce multiple scripting runtimes merely to accommodate different preferences.

### 10.3 Upstream custom scripting compatibility

Upstream AzuraCast permits custom Liquidsoap configuration and scripting.

Audit the actual capabilities exposed through this mechanism.

Determine which capabilities are required within the supported AzuraCast-BSD scope.

Distinguish between:

- Existing application-generated station configuration.
- Administrator-defined processing customization.
- General-purpose Liquidsoap language functionality.
- Features outside the intended project scope.

Do not claim compatibility with arbitrary Liquidsoap scripts unless that compatibility has actually been implemented and tested.

Provide clear migration guidance for supported custom configurations.

### 10.4 Configuration validation

Validate processing graphs and associated configuration before activating them.

Detect and report:

- Unsupported processing operations.
- Invalid parameter combinations.
- Incompatible audio formats.
- Invalid graph connections.
- Missing resources.
- Unsupported output configurations.
- Unsafe or excessive resource requirements.

A failed configuration change should not unnecessarily replace a functioning station configuration.

---

## 11. PostgreSQL database architecture

### 11.1 Production database

PostgreSQL is the required production database.

The primary integrated installation must include a local PostgreSQL service.

Do not make the application dependent on a particular external infrastructure database.

Database connection settings, credentials and storage paths must remain configurable.

### 11.2 Database compatibility audit

Audit upstream database assumptions, including:

- SQL dialect.
- ORM configuration.
- Schema definitions.
- Schema migrations.
- Indexes.
- Constraints.
- Transaction semantics.
- Locking behavior.
- JSON handling.
- Date and time handling.
- Character encoding.
- Collation.
- Case sensitivity.
- Full-text search.
- Database-specific functions.
- Database-specific queries.
- Automatic identifier generation.
- Upsert semantics.

Do not assume that successful schema creation demonstrates PostgreSQL compatibility.

### 11.3 Functional qualification

Validate PostgreSQL behavior against actual application workflows, including:

- User authentication.
- Station creation.
- Media scanning.
- Playlist management.
- Scheduling.
- Track requests.
- Now-playing updates.
- Listener statistics.
- Configuration changes.
- Background processing.
- Backup and restoration.
- Concurrent operations.
- Database migrations.

### 11.4 Migration from upstream installations

Where an existing MySQL or MariaDB installation must be migrated, provide a documented and validated migration mechanism.

Preserve existing data and relationships.

Account for differences in:

- Data types.
- Identifier generation.
- Character encoding.
- Collation.
- JSON representation.
- Date and time representation.
- Boolean values.
- Constraints.
- Indexes.
- Database-specific defaults.

Do not introduce silent data loss or incompatible conversions.

Migration tooling may interact with an existing upstream database without making MySQL or MariaDB production runtime dependencies.

---

## 12. Persistent storage and data protection

### 12.1 Storage separation

Separate operating system files and application binaries from persistent application data.

Support externally mounted storage for:

- Music libraries.
- Station configuration.
- Database files.
- Playlists.
- Media metadata.
- Application configuration.
- Station artwork.
- Recordings where supported.
- Logs where appropriate.
- Backups.
- Other data required for restoration.

Storage locations must be configurable through documented installation or application configuration.

Do not hardcode paths specific to a development or production server.

Support ZFS-backed storage without requiring ZFS for ordinary application functionality.

### 12.2 Missing-mount protection

The application must never interpret an unavailable or temporarily unmounted media filesystem as an intentional deletion of the music library.

Preserve and extend the existing missing-mount protection work.

The application must distinguish between:

- A deliberately removed media file.
- A temporarily unavailable filesystem.
- An inaccessible mount.
- A permission failure.
- An incomplete scan.
- A storage or I/O error.
- An intentionally empty media library.

Storage failures must be detected explicitly, reported clearly and handled without destructive catalog updates.

Do not perform destructive synchronization or database cleanup when the completeness of the media scan cannot be established.

A failed scan must not silently erase playlists, media metadata or existing station relationships.

### 12.3 Recovery and backup

Support documented procedures for:

- Application configuration backup.
- PostgreSQL backup.
- Media library backup.
- Station configuration backup.
- Restoration into a fresh installation.
- Restoration following an interrupted upgrade.
- Recovery from unavailable storage.

Filesystem snapshots are useful but must not be treated as a substitute for independent backups.

Database backup and snapshot procedures must account for database consistency.

Backup and restoration must not depend on a particular storage vendor, filesystem or infrastructure provider.

---

## 13. Installation and native FreeBSD packaging

### 13.1 Installation model

The integrated single-jail installation is the primary supported deployment model.

Do not retain a distributed deployment as the default merely because upstream architecture or historical project decisions used it.

Audit the current installer and reconcile it with this requirement.

The application installer must not attempt to provision or reconfigure unrelated host infrastructure.

Jail creation, host networking, firewall rules, DNS configuration and external reverse-proxy configuration are separate administrative responsibilities.

### 13.2 Installer requirements

The installer must be:

- Reproducible.
- Idempotent where appropriate.
- Explicit about configuration changes.
- Safe when rerun.
- Capable of detecting incomplete installations.
- Capable of detecting incompatible existing installations.
- Compatible with native FreeBSD package management.
- Suitable for production deployment without compilation.

The installer must not silently overwrite administrator configuration, existing databases, media libraries or certificates.

Provide clear diagnostics when required dependencies or configuration are missing.

Preserve upstream administrative initialization and setup workflows wherever practical.

Do not embed deployment-specific configuration in the installer.

### 13.3 Package construction

Use native FreeBSD package construction and distribution mechanisms.

Support package construction using the FreeBSD ports framework and Poudriere where appropriate.

Investigate appropriate package boundaries based on actual runtime responsibilities and dependency requirements.

Do not create unnecessary packages or components merely for architectural symmetry.

Production deployment must not require:

- Cargo compilation.
- C or C++ compilation.
- Node.js frontend compilation.
- Git checkouts.
- Composer dependency resolution.
- npm dependency resolution.
- Other development-oriented build operations.

Any required generated application assets must be prepared during the build or packaging process.

Production runtime dependencies must be declared explicitly.

### 13.4 Service management

Provide native FreeBSD rc.d integration.

Define and validate:

- Service startup ordering.
- Database readiness.
- Application readiness.
- Audio engine startup.
- Icecast startup.
- nginx startup.
- Background worker startup where required.
- Graceful shutdown.
- Restart behavior.
- Configuration validation.
- Failure reporting.

Do not retain Linux-specific service management or container supervision mechanisms without a demonstrated requirement.

Avoid unnecessary service supervisors where native FreeBSD mechanisms provide equivalent functionality.

### 13.5 Upgrades

Document and test:

- Package upgrades.
- Configuration preservation.
- Database migrations.
- Application compatibility.
- Service restart behavior.
- Recovery from interrupted upgrades.
- Rollback limitations.
- Preservation of media and station configuration.

An upgrade must not require rebuilding the entire production jail.

Do not assume that database migrations can always be reversed automatically.

---

## 14. Current development environment

This section describes the currently available development infrastructure.

It is not a product requirement and must not influence production defaults.

### 14.1 Authoritative development checkout

VS Code on Windows provides the workstation interface. Codex operates on the authoritative native FreeBSD checkout over SSH.

The authoritative development checkout is:

bsdbuild:/repos/azuracast-bsd

Normal source changes, Git operations and local commits take place in this FreeBSD checkout.

The Windows checkout is a synchronized mirror:

C:\Users\annes\source\repos\azuracast-bsd

Use the Windows mirror for workstation access and review. Do not treat it as the authoritative source or as an independently evolving development branch.

### 14.2 Native FreeBSD build environment

Native FreeBSD compilation and testing take place in the dedicated build jail containing the authoritative checkout.

Current connection details:

- SSH alias: bsdbuild
- Remote repository: /repos/azuracast-bsd
- Target architecture: FreeBSD amd64
- Build user: unprivileged

Existing VS Code tasks execute native Cargo builds and tests over SSH. Synchronization must preserve the FreeBSD checkout as authoritative.

Preview rsync operations before mirroring changes from FreeBSD to Windows. Exclude build artifacts and preserve unrelated Windows changes. Do not overwrite authoritative FreeBSD changes with stale Windows mirror contents.

The current workflow uses rsync through Arch WSL and Windows OpenSSH.

Reuse the established development workflow with FreeBSD as the authoritative checkout and Windows as the mirror.

Do not introduce an additional remote development architecture without justification.

These paths and connection details belong to the development environment only.

They must not be embedded in the application, production installer or production configuration.

### 14.3 Privilege restrictions

The build account is intentionally unprivileged.

Do not request root access merely to install development dependencies.

Use:

- Private build-user caches.
- User-owned development directories.
- Unprivileged test services.
- Unprivileged ports.
- Temporary test databases.
- Isolated test data.
- Reproducible development dependencies.

Tests requiring privileged installation or production-like service management must be identified separately.

Such tests must be qualified in an appropriate disposable environment rather than by granting unnecessary privileges to the existing build account.

### 14.4 Production infrastructure protection

Do not modify the production host or its operational services during application development.

This includes:

- Firewall configuration.
- DNS.
- DHCP.
- IPv6 prefix delegation.
- Router advertisements.
- PKI.
- Reverse proxies.
- Production databases.
- Existing operational jails.
- Filesystems containing production data.
- Public DNS or CDN configuration.

Production infrastructure changes require separate authorization and deployment planning.

### 14.5 Git workflow

Preserve existing branch history and completed work.

Before making changes:

- Identify the active branch.
- Inspect the working tree.
- Review existing milestone documentation.
- Identify uncommitted changes.
- Establish the relationship between local and remote branches.

Do not discard user changes.

Do not force-push, rewrite history or delete branches without explicit authorization.

Do not commit credentials, private keys, production certificates, API tokens or other secrets.

---

## 15. Technical, mathematical and computational audit

Before introducing major architectural changes, perform a structured audit.

### 15.1 Technical audit

Establish:

- Current repository architecture.
- Current subsystem boundaries.
- Current dependencies.
- Current implementation status.
- Existing functional coverage.
- Existing regression coverage.
- Existing architectural documentation.
- Known correctness defects.
- Known performance deficiencies.
- Known security concerns.
- Known deployment limitations.

Distinguish demonstrated defects from theoretical concerns.

### 15.2 Mathematical audit

Where relevant to audio processing, establish the mathematical foundations of:

- Sample-clock progression.
- Resampling.
- Mixing.
- Gain adjustment.
- Crossfade curves.
- Loudness measurement.
- Normalization.
- Limiting.
- Buffer occupancy.
- Scheduling jitter.
- Encoder timing.
- HLS segmentation.

Investigate numerical precision, stability and accumulated error.

Use recognized standards and primary technical sources where appropriate.

Do not introduce mathematical complexity where established implementations already satisfy the requirements.

### 15.3 Computational audit

Investigate:

- Algorithmic complexity.
- Memory complexity.
- Allocation behavior.
- Cache locality.
- Data copying.
- Buffer ownership.
- Thread synchronization.
- Lock contention.
- Process creation overhead.
- Interprocess communication.
- Encoder duplication.
- I/O behavior.
- Scheduling overhead.

Identify actual bottlenecks using measurements and profiling.

Do not assume that a native implementation is automatically faster merely because it is native.

---

## 16. Development methodology

Before introducing major architectural changes:

1. Audit the current repository and document its actual implementation.
2. Establish the exact upstream AzuraCast reference version.
3. Establish the exact upstream Liquidsoap reference version.
4. Identify existing functionality.
5. Identify incomplete functionality.
6. Identify architectural deficiencies.
7. Distinguish demonstrated defects from theoretical concerns.
8. Establish reproducible functional baselines.
9. Establish reproducible performance baselines.
10. Propose changes with explicit rationale.
11. Define measurable acceptance criteria.
12. Implement changes incrementally.
13. Run native FreeBSD regression tests.
14. Document results, limitations and remaining work.

Do not discard functioning code merely because a different implementation appears more elegant.

Do not claim upstream parity without evidence.

Do not treat successful compilation as sufficient functional qualification.

Do not introduce unrelated refactoring into a narrowly scoped milestone unless necessary for correctness.

If a proposed change affects multiple subsystems, explain the dependencies and justify the implementation order.

Keep individual changes reviewable and reversible wherever practical.

---

## 17. Performance and computational qualification

### 17.1 Representative workloads

Measure the audio engine under representative workloads, including:

- Single-station broadcasting.
- Multiple simultaneous stations.
- Multiple output formats.
- Multiple output bitrates.
- Crossfading.
- Loudness normalization.
- Live DJ transitions.
- HLS generation.
- Slow output endpoints.
- Unavailable output endpoints.
- Missing media storage.
- Long-duration unattended operation.

### 17.2 Measurements

Collect measurements for:

- CPU utilization.
- Memory consumption.
- Peak memory consumption.
- Audio processing latency.
- Scheduling jitter.
- Buffer occupancy.
- Audio underruns.
- Encoding overhead.
- Process creation overhead where applicable.
- Output interruption duration.
- Recovery time.
- Audio quality.
- Audio continuity.
- Station scalability.

Where appropriate, investigate the computational complexity and memory behavior of important algorithms.

Use profiling to identify actual bottlenecks before optimizing them.

### 17.3 Comparative benchmarking

Compare the native Rust engine against the relevant upstream Linux implementation using equivalent workloads and output quality settings.

Ensure comparisons account for:

- Codec.
- Bitrate.
- Sample rate.
- Channel count.
- Audio processing configuration.
- Station count.
- Output count.
- Input media.
- Hardware.
- Operating environment.
- Measurement methodology.

Distinguish operating-system differences from audio-engine implementation differences.

Do not present incomparable benchmark results as direct evidence of superiority.

### 17.4 Audio correctness

Performance measurements must be accompanied by appropriate audio correctness tests.

Investigate:

- Sample continuity.
- Unexpected silence.
- Clipping.
- Distortion.
- Channel mapping.
- Sample-rate conversion accuracy.
- Transition behavior.
- Loudness compliance.
- Encoder output validity.
- Metadata synchronization.

Lossy codec output must be evaluated using suitable quality and correctness criteria rather than requiring byte-identical encoded output across different implementations.

### 17.5 Optimization objectives

The objective is a demonstrably efficient and reliable broadcasting engine.

Prioritize:

- Lower unnecessary CPU consumption.
- Reduced memory consumption.
- Predictable processing latency.
- Stable audio output.
- Efficient scaling across stations.
- Reduced duplicated encoding work.
- Reliable failure recovery.
- Long-term operational stability.

Performance improvements must not come at the expense of audio correctness, reliability or maintainability.

---

## 18. Security requirements

Security must be integrated into the architecture rather than added as an afterthought.

Audit:

- Authentication.
- Authorization.
- Session management.
- Password handling.
- API authentication.
- Reverse-proxy trust.
- File uploads.
- Media parsing.
- Database access.
- Configuration permissions.
- Script execution.
- Dependency security.
- Secret storage.
- TLS configuration.
- Administrative recovery mechanisms.

Apply least-privilege principles to application processes and service accounts.

Do not run application components as root unless a specific requirement justifies it.

Avoid unnecessary listening sockets.

Do not expose internal control APIs, database services or administrative interfaces unintentionally.

Treat uploaded media and administrator-provided scripts as potentially untrusted inputs.

Validate configuration before activating it.

Do not disable security mechanisms merely to make development tests pass.

Audit the licensing and redistribution implications of production dependencies.

---

## 19. Proposed development milestone structure

The following is a proposed ordering, subject to reconciliation with completed repository milestones and actual subsystem dependencies.

### Milestone A — Repository and upstream audit

- Establish the current implementation.
- Identify the upstream reference versions.
- Review completed milestones.
- Document functional parity and gaps.
- Identify architectural conflicts.
- Identify deployment-specific assumptions or hardcoding.

### Milestone B — Existing correctness and storage protection

- Preserve completed regression fixes.
- Validate missing-mount protection.
- Validate catalog consistency.
- Establish storage failure behavior.
- Resolve demonstrated correctness defects.

### Milestone C — Audio engine architecture and baseline

- Establish functional benchmarks.
- Establish performance benchmarks.
- Audit the current processing pipeline.
- Establish mathematical and computational foundations.
- Define clock and buffer semantics.
- Investigate the audio graph architecture.

### Milestone D — Incremental audio processing

- Reduce unnecessary whole-track processing.
- Validate incremental decoding.
- Improve buffering and scheduling where justified.
- Qualify DSP and transitions.

### Milestone E — Encoding and output architecture

- Evaluate native codec implementations.
- Investigate shared encoding.
- Qualify Icecast outputs.
- Qualify HLS outputs.
- Validate output failure isolation.

### Milestone F — Configuration and scripting

- Evaluate scripting alternatives.
- Establish the validated graph configuration mechanism.
- Implement supported customization.
- Document migration from relevant Liquidsoap configurations.

### Milestone G — PostgreSQL qualification

- Audit database assumptions.
- Complete required compatibility work.
- Validate migrations.
- Validate actual application workflows.
- Qualify backup and restoration.

### Milestone H — Integrated application qualification

- Validate application-to-engine integration.
- Validate station management.
- Validate public pages.
- Validate administrative configuration.
- Validate configurable website identity.
- Validate configurable public URL handling.
- Validate reverse-proxy compatibility.
- Validate deployment independence.

### Milestone I — Native packaging and installation

- Complete the integrated installer.
- Establish package construction.
- Qualify native rc.d services.
- Validate upgrades and restoration.
- Remove unnecessary production development dependencies.

### Milestone J — Production readiness

- Perform long-duration broadcasting tests.
- Validate representative station workloads.
- Validate failure recovery.
- Complete security review.
- Complete deployment documentation.
- Qualify the application for production installation.

This milestone structure is not an instruction to restart completed work.

Preserve existing milestone identifiers and completed work wherever practical.

Reconcile this proposed ordering with the repository's current state before adopting it.

---

## 20. Production acceptance criteria

Before AzuraCast-BSD is considered ready for production deployment, demonstrate that:

- It installs natively on FreeBSD.
- It operates within a dedicated integrated VNET jail.
- It does not require Docker, Linuxulator or Linux virtual machines.
- It does not require Liquidsoap.
- It does not require SHOUTcast.
- It uses PostgreSQL.
- It can manage multiple independent stations.
- Automated broadcasting operates reliably.
- Live DJ transitions operate reliably.
- Supported audio output formats operate correctly.
- Icecast streaming operates correctly.
- HLS operates correctly.
- Metadata remains accurate.
- Output failures are isolated appropriately.
- Missing media storage does not cause destructive catalog updates.
- The application survives expected service restarts.
- Persistent configuration and media survive upgrades.
- Backup and restoration procedures are validated.
- Website name and branding remain administrator-configurable.
- Station names and branding remain independently configurable.
- The public base URL remains administrator-configurable.
- The application operates correctly behind a trusted reverse proxy.
- The application does not depend on a particular reverse proxy or CDN provider.
- Administrative access remains available under supported TLS configurations.
- Deployment-specific configuration can be changed without recompilation.
- Production installation does not require compilation.
- Native FreeBSD regression tests pass.
- Performance measurements are documented.
- Known limitations are documented.

### Deployment independence qualification

Test installations using different administrator-supplied hostnames, website names, station names, storage paths and network configurations.

Demonstrate that changing these values does not require application source changes.

Where practical, qualify both direct-access and reverse-proxy deployment configurations.

Do not declare production readiness based solely on a successful build or a short demonstration.

---

## 21. Documentation requirements

Maintain documentation covering:

- Product architecture.
- Supported FreeBSD environments.
- Installation.
- Configuration.
- Website identity and branding.
- Station management.
- Audio engine architecture.
- Supported codecs and transports.
- Audio graph configuration.
- Supported scripting capabilities.
- Database architecture.
- Upstream migration.
- Storage configuration.
- Backup and restoration.
- Reverse-proxy deployment.
- TLS configuration.
- Security considerations.
- Package construction.
- Development workflow.
- Testing methodology.
- Performance measurements.
- Known limitations.

Clearly distinguish:

- Implemented functionality.
- Tested functionality.
- Proposed functionality.
- Experimental functionality.
- Unsupported functionality.

Development-environment documentation must remain separate from general installation documentation.

Production deployment examples must use clearly identified example values or administrator-supplied configuration.

Do not publish private infrastructure details or credentials as part of the product documentation.

---

## 22. Immediate assignment to Codex

Treat this document as the governing architectural direction for AzuraCast-BSD.

It is not authorization to implement every subsystem simultaneously.

First, reconcile these requirements with:

- The current repository.
- The active branch.
- Existing architecture documentation.
- Completed milestones.
- Current regression tests.
- Existing upstream parity documentation.
- Current installer implementation.
- Current audio engine implementation.
- Current PostgreSQL work.
- Existing packaging work.

Produce a structured assessment identifying:

1. Requirements already satisfied.
2. Requirements partially satisfied.
3. Requirements not yet implemented.
4. Conflicts between the current implementation and this brief.
5. Deployment-specific assumptions or hardcoded configuration.
6. Outstanding architectural decisions.
7. Existing code that should be preserved.
8. Existing code that may require replacement, with justification.
9. Existing completed milestones that should remain unchanged.
10. Recommended milestone ordering.
11. Required functional tests.
12. Required mathematical and computational investigations.
13. Required performance benchmarks.
14. Required production qualification tests.
15. Blockers and uncertainties.

Do not invent missing requirements.

Do not silently introduce architectural changes.

Do not begin an unrelated rewrite.

Do not modify production infrastructure.

Preserve completed work and continue from the actual current development state.

Where the evidence is insufficient to make an architectural decision, identify the missing evidence and propose a focused investigation.

The immediate deliverable is an accurate repository assessment and a practical development roadmap aligned with this brief.

Subsequent implementation should proceed incrementally, with explicit acceptance criteria and native FreeBSD qualification.

---

## 23. Final objective

The ultimate deliverable is a stable, efficient, secure, maintainable, native FreeBSD radio broadcasting and station management platform suitable for continuous production operation.

AzuraCast-BSD should preserve the strengths of upstream AzuraCast while eliminating unnecessary production complexity and replacing unsuitable architectural components with well-engineered native alternatives.

It must remain a general-purpose product, configurable and deployable by FreeBSD administrators independently of the infrastructure used to develop it.

Above all:

Keep it simple.

Measure before optimizing.

Preserve what works.

Replace what demonstrably needs replacing.

Do not confuse a deployment with a product.

Do one thing at a time, and do it properly.
