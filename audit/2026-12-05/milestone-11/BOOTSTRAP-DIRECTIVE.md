# AzuraCast-BSD — Milestone 11
## Native Bootstrap Implementation Brief

### 1. Objective

Implement the native FreeBSD installation and bootstrap workflow for AzuraCast-BSD, based on the completed M11 upstream bootstrap reconnaissance.

The objective is to preserve the functionality, familiarity and operational semantics of upstream AzuraCast while replacing Docker-specific deployment mechanisms with the established native FreeBSD architecture.

This is a port, not a redesign of AzuraCast.

The implementation shall support:

- Interactive console installation, including installation over SSH.
- Optional interactive web-based installation.
- Unattended infrastructure initialization.
- Configuration-preserving reinstallation.
- Recovery from interrupted or unsuccessful initialization.
- Handover to the existing AzuraCast first-run web experience.

### 2. Authoritative references

Use the following as the implementation baseline:

- Preserved upstream branch: `reference/azuracast-0.24.1`
- Upstream reference commit: `f8b98eb07aa218ab240b9021b7d4fd56c785deea`
- Authoritative native working tree: `/repos/azuracast-bsd`
- Native branch: `milestone11/native-distribution`
- Native reconnaissance baseline: `99d941009ab42398c46eba99a6446258e6b6ff72`
- Completed M11 bootstrap reconnaissance report and associated source manifest, environment ledger and questionnaire inventory.

Inspect the current working tree and reconcile subsequent changes before implementation. The reconnaissance baseline is an evidence reference, not an instruction to reset the branch.

Preserve previously accepted milestone implementations and qualification results.

### 3. Non-negotiable architectural principles

#### 3.1 Self-contained deployment

AzuraCast-BSD shall operate as a self-contained application within a single FreeBSD jail or equivalent native FreeBSD installation.

All required application services shall operate within that installation, including:

- PostgreSQL
- Valkey
- Nginx
- PHP and PHP-FPM
- Icecast
- The native broadcasting engine
- Centrifugo
- SFTPGo
- Application workers and scheduled tasks

Do not introduce a multi-jail service architecture.

Do not require external database, cache, streaming or orchestration services.

In particular, PostgreSQL shall be provisioned locally and dedicated to AzuraCast. An external PostgreSQL server shall not be offered as a bootstrap configuration option.

The installation must remain independent of any PostgreSQL instance used by the host's infrastructure.

#### 3.2 Native FreeBSD operation

Use the established native package distribution, service identities, rc.d integration and M10 lifecycle architecture.

Do not introduce:

- Docker
- Podman
- Docker Compose
- Supervisor
- Linux container-management infrastructure
- A competing service controller
- A permanent bootstrap daemon
- Additional programming languages or frameworks merely to implement bootstrap

Software installation and updates belong to the native FreeBSD package-management system.

#### 3.3 Zero code duplication

The console and web interfaces are presentation layers over one shared bootstrap implementation.

There shall be one authoritative implementation of:

- Configuration schema
- Default values
- Configuration validation
- Credential generation
- Configuration serialization
- Infrastructure initialization
- Database initialization and migration
- Service lifecycle operations
- Readiness verification
- Installation-state detection
- Reinstallation
- Failure recovery
- Bootstrap completion

Reuse existing upstream and native implementations wherever possible.

Where functionality is currently coupled to Symfony Console, extract the reusable underlying logic into shared services rather than duplicating it in web controllers.

Do not introduce a second configuration parser, migration engine, service lifecycle manager or application onboarding implementation.

### 4. Installation workflow

The native installation shall follow this conceptual sequence:

```text
Native package installation
            |
            v
Detect existing installation state
            |
            v
Select bootstrap mode
       /    |     \
 Console   Web   Unattended
       \    |     /
            v
Shared bootstrap implementation
            |
            v
Native infrastructure initialization
            |
            v
Operational readiness verification
            |
            v
Bootstrap completion
            |
            v
Existing AzuraCast web application
```

The existing AzuraCast application determines whether the user is directed to first-run registration, an incomplete first-run workflow or the normal application login page.

### 5. Bootstrap interface selection

#### 5.1 Console-first operation

The console is the primary installation entry point.

Following native package installation, the administrator shall be offered a choice of bootstrap interface.

The complete infrastructure installation must be possible through a local terminal or SSH connection without requiring a browser.

The console interface shall retain the familiar upstream interactive questionnaire wherever applicable.

On successful completion, display the URL through which the administrator can access the normal AzuraCast web application.

Do not start a temporary web listener when console installation has been selected.

Do not make package installation depend on an interactive terminal. Provide an explicit post-installation bootstrap entry point suitable for both interactive and automated package-management environments.

#### 5.2 Optional web interface

The temporary web interface is a convenience, not an installation prerequisite.

When selected, it shall:

- Present the same configuration options as the console.
- Use the same defaults and validation.
- Invoke the same bootstrap services.
- Display initialization progress and actionable errors.
- Support safe retry after failure.
- Hand the browser over to the normal AzuraCast application following successful readiness verification.
- Terminate its temporary listener after successful handover.

Use port `15000` as the proposed default bootstrap port.

A command-line port override may be implemented to accommodate port conflicts. This is a proposed operational convenience, not a mandatory product feature.

The bootstrap interface shall not become a permanent application endpoint.

#### 5.3 Unattended installation

Preserve the equivalent of upstream's `--defaults` capability.

Unattended installation shall use the same shared bootstrap implementation without requiring either an interactive terminal or a browser.

Provide meaningful exit statuses and useful diagnostics.

Unattended operation must not implicitly authorize destructive actions or reinstallation of an existing configured instance.

### 6. Bootstrap questionnaire

Preserve the upstream fresh-install questionnaire, excluding Docker-specific functionality.

The reconnaissance established the following applicable upstream defaults:

| Configuration | Default |
|---|---|
| Installation language | `en_US` |
| Customize ports | No |
| HTTP port | 80 |
| HTTPS port | 443 |
| SFTP port | 2022 |
| Minimum station allocation port | 8000 |
| Maximum station allocation port | 8499 |
| Automatically block bots and crawlers | No |

Individual port questions shall be presented when port customization is selected.

Reuse upstream configuration definitions, translations, default-generation logic and station port-allocation rules wherever applicable.

Preserve the existing station allocation semantics, including reserved-port handling. Correct inadequate port validation rather than reproducing known defects.

Remove Docker-specific questions, including:

- Docker installation
- Docker Compose installation
- Docker release-channel and image management
- Web-based Docker updates
- Docker image cleanup
- Podman configuration

Do not automatically promote every available environment variable into a bootstrap question.

Additional questions shall be introduced only where the native architecture genuinely requires a decision or where explicitly authorized by this brief.

### 7. PostgreSQL initialization

PostgreSQL is the exclusive database backend.

Automatically provision the dedicated local PostgreSQL instance using the established native PostgreSQL implementation.

Reuse:

- The accepted PostgreSQL schema baseline.
- Existing PostgreSQL migrations.
- Native database migration commands.
- Existing database backup and recovery mechanisms.
- Existing database configuration contracts.

Generate database credentials automatically for a genuinely fresh installation.

Preserve existing credentials during reinstallation.

Do not regenerate credentials merely because bootstrap has been invoked again.

Do not initialize a new PostgreSQL cluster over an existing cluster.

Database schema initialization and migration shall remain explicit installation or upgrade operations, not ordinary rc.d startup side effects.

Correct the outer setup command's failure-propagation deficiencies identified in reconnaissance.

A failed database migration must prevent successful bootstrap completion.

### 8. Storage configuration

Default to self-contained local storage using the established native data-directory layout.

Reuse the trusted bootstrap configuration contract, including:

- `AZURACAST_ENV_FILE`
- `AZURACAST_DATA_DIR`

Preserve the separation between package-owned application code and persistent application data.

Do not require external storage pools, network filesystems or host-specific mount arrangements.

Retain existing AzuraCast storage-location functionality so administrators can subsequently configure:

- Independent media storage for individual stations.
- Shared media storage where appropriate.
- Additional storage locations.
- Recordings and podcast storage.
- Backup storage.

Do not introduce a single mandatory media pool.

Explicitly configured station storage locations must remain independent of the default application data directory.

### 9. TLS and certificate management

Preserve all three supported certificate-management modes.

#### 9.1 Self-signed certificates

Retain automatic self-signed certificate generation for initial operation when no suitable certificate exists.

Reuse existing certificate-generation functionality wherever applicable.

#### 9.2 Administrator-supplied certificates

Allow the administrator to supply an existing certificate chain and private key.

This includes certificates issued by an organization's internal PKI.

Validate:

- Certificate and private-key readability.
- PEM format.
- Certificate/private-key correspondence.
- Certificate-chain suitability.
- Appropriate file ownership and permissions.

Do not introduce a dependency on a particular PKI implementation.

#### 9.3 Let's Encrypt

Preserve upstream AzuraCast Let's Encrypt and ACME functionality.

Reuse existing implementations of:

- Certificate issuance.
- ACME challenge handling.
- Certificate renewal.
- Certificate activation.
- Associated service reloads.

Adapt native paths, service ownership and reload mechanisms where required.

Do not introduce a competing ACME client or certificate-management subsystem without demonstrated necessity and explicit approval.

As in upstream AzuraCast, unsuccessful initial ACME issuance shall not prevent operation using a suitable fallback certificate.

Preserve existing certificates, private keys, ACME account state and renewal configuration during reinstallation.

### 10. Web bootstrap appearance

The temporary web bootstrap shall retain the existing AzuraCast visual identity.

Reuse existing:

- Artwork
- Logos
- Typography
- Colour schemes
- Icons
- Translations
- Applicable frontend components and styles

Do not create a separate AzuraCast-BSD branding system.

The transition from temporary bootstrap to the normal application should appear to the administrator as a continuation of the same installation experience.

Reuse packaged frontend assets rather than maintaining independent copies.

The bootstrap frontend must remain functional before the normal database-backed application has been initialized.

### 11. Existing installation detection and reinstallation

An existing installation shall not categorically prevent bootstrap from being invoked again.

When an existing installation is detected during an explicit bootstrap invocation, ask the administrator whether they wish to reinstall.

The console interaction is authoritative:

```text
An existing AzuraCast installation has been detected.

Your existing configuration and data will be preserved.

Would you like to reinstall AzuraCast? [y/N]:
```

If web bootstrap has been selected, present the equivalent question using the shared installation-state and confirmation logic.

Do not require a graphical interface to authorize reinstallation.

The default answer shall be No.

#### 11.1 Preservation requirements

Reinstallation shall preserve:

- Existing application configuration.
- Existing database and database credentials.
- Administrator and user accounts.
- Stations and station settings.
- Media files.
- Playlists.
- Recordings and podcasts.
- Storage-location definitions.
- Certificates and private keys.
- ACME configuration and account state.
- SFTP host keys.
- Other persistent application data.

Reuse existing configuration values rather than resetting them to fresh-install defaults.

Preserve explicitly configured zero, false and empty values where they are valid.

Back up configuration files before modification.

Use the existing native database backup and migration mechanisms when schema changes are required.

#### 11.2 Installation-state distinctions

Distinguish between:

- Fresh installation.
- Interrupted or incomplete bootstrap.
- Configured installation.
- Configured installation requiring repair.
- Explicitly authorized reinstallation.
- Package upgrade.

Do not infer that an installation is fresh merely because one configuration file is missing or malformed.

Existing persistent data must not be overwritten as a consequence of failed installation detection.

Ordinary package upgrades and service restarts must not automatically reopen the bootstrap listener.

A destructive factory reset is outside the normal reinstallation workflow and is not authorized by this brief.

### 12. Initialization and operational readiness

Reuse existing native initialization and service lifecycle functionality.

The shared bootstrap engine shall coordinate the applicable operations established by upstream reconnaissance, including:

- Persistent directory initialization.
- Configuration generation.
- Credential and key generation.
- Database provisioning and migration.
- Cache initialization.
- Default backup storage initialization.
- Native service configuration.
- Station configuration refresh where applicable.
- Service startup.
- Normal web application readiness verification.

Do not introduce another resident process manager.

Use the existing `azuractl`, native lifecycle classes and rc.d integration.

Bootstrap success must be based on verified operational readiness, not simply on successful process creation or the existence of configuration files.

Verify, as applicable:

- PostgreSQL availability and authenticated connectivity.
- Required application schema state.
- Valkey availability.
- Persistent storage accessibility.
- Required native service readiness.
- Correct service ownership.
- Nginx and PHP-FPM operation.
- Availability of the normal AzuraCast web application.
- Readiness of required supporting services.

Optional or deferrable functionality shall not incorrectly prevent completion. Preserve upstream's nonfatal treatment of initial ACME failure where a usable fallback certificate exists.

### 13. Handover to the existing first-run experience

The infrastructure bootstrap and application first-run experience are separate stages.

The bootstrap configures and initializes the installation.

The existing first-run experience configures the application.

Do not duplicate or replace existing functionality for:

- Initial Super Administrator registration.
- Administrator authentication.
- First station creation.
- General application settings.
- Application onboarding completion.

For a fresh installation, hand over to the existing `/setup/register` workflow.

For a partially completed first-run experience, allow existing application logic to resume onboarding.

For a reinstalled and already configured instance, hand over to the normal application login or appropriate existing application route.

Do not reset `setup_complete_time` merely because infrastructure bootstrap or reinstallation has occurred.

Maintain a distinct infrastructure-bootstrap completion state.

For web bootstrap, coordinate successful handover and listener shutdown so that the browser reaches the normal application without leaving a permanent bootstrap endpoint.

For console bootstrap, print the normal application URL and exit successfully.

### 14. Failure handling and recovery

Bootstrap shall remain recoverable following unsuccessful or interrupted initialization.

Implement shared failure-handling semantics for console, web and unattended operation.

Requirements:

- Propagate actual command and migration failures.
- Provide actionable diagnostics.
- Preserve successfully completed initialization work.
- Support safe, idempotent retry.
- Avoid duplicate service processes.
- Avoid duplicate database initialization.
- Avoid unnecessary credential or certificate regeneration.
- Preserve existing application data.
- Use atomic configuration replacement where appropriate.
- Maintain sufficient durable state to distinguish incomplete initialization from completed installation.

Do not mark bootstrap complete until required readiness checks succeed.

Do not claim that a partially successful installation is operational.

Avoid logging secrets, including database passwords and private keys.

Correct relevant inherited defects identified by reconnaissance, including weak credential generation, inadequate configuration validation and ignored command return statuses.

### 15. Proportionate security

The bootstrap is an initial application-configuration facility.

A fresh installation has no existing AzuraCast administrator account and therefore cannot require authentication against an already established application identity.

Do not introduce a separate permanent authentication system for bootstrap.

Use the existing native administrative and service-ownership boundaries.

The temporary web listener shall only be activated when explicitly selected and shall not remain available after successful initialization.

Use appropriate existing mechanisms for request validation, input validation, concurrent initialization prevention and protection of credentials.

Do not expose an unrestricted privileged command-execution interface.

Do not introduce a permanent privileged web broker.

Security measures shall be proportionate to the actual deployment and initialization requirements, without imposing unnecessary dependencies or administrative complexity.

### 16. Implementation approach

Proceed incrementally.

#### Phase A — Reuse and consolidation

Identify existing upstream and native functionality applicable to bootstrap.

Produce a concise reuse matrix identifying:

- Existing functionality to reuse directly.
- Existing functionality requiring extraction into shared services.
- Existing functionality requiring native adaptation.
- Docker-specific functionality to remove.
- Genuinely missing functionality.

Establish the shared bootstrap implementation and configuration contract before implementing either presentation layer.

#### Phase B — Console bootstrap

Implement and qualify the complete console-first workflow.

Include fresh installation, unattended initialization, existing installation detection, configuration-preserving reinstallation and interrupted-installation recovery.

The console implementation must be independently functional before the optional web interface is introduced.

#### Phase C — Optional web bootstrap

Implement the temporary web presentation layer using existing AzuraCast artwork and frontend assets.

Invoke the same shared bootstrap functionality used by the console.

Qualify equivalent configuration results, progress reporting, failure recovery, handover and listener termination.

#### Phase D — Native installed qualification

Qualify the complete workflow in a disposable native FreeBSD installation environment.

Do not perform destructive or experimental installation tests against an operational AzuraCast instance.

### 17. Acceptance criteria

The implementation shall demonstrate:

| Test | Required outcome |
|---|---|
| Fresh console installation | Complete infrastructure initialization over SSH without a browser |
| Fresh web installation | Equivalent initialization using the temporary web interface |
| Unattended installation | Successful initialization without interactive input |
| Interface parity | Equivalent effective configuration for equivalent inputs |
| Self-contained deployment | No external database or supporting-service dependency |
| Default storage | Functional local storage without external mounts |
| Station storage independence | Existing independent and shared storage functionality preserved |
| Self-signed TLS | Functional initial HTTPS operation |
| Supplied certificate | Valid administrator-supplied certificate successfully activated |
| Let's Encrypt | Existing issuance and renewal functionality retained |
| ACME failure | Suitable fallback certificate permits continued operation |
| Existing installation detection | Explicit reinstallation confirmation required |
| Reinstallation declined | Existing installation remains unchanged |
| Reinstallation accepted | Existing configuration and persistent data preserved |
| Interrupted initialization | Safe retry without unnecessary destructive operations |
| Migration failure | Bootstrap remains incomplete and reports the failure |
| Service startup failure | Bootstrap remains incomplete and reports the failure |
| First-run handover | Existing administrator/station/settings workflow reused |
| Existing-instance handover | Normal application login or existing appropriate route |
| Bootstrap termination | Temporary listener unavailable after successful completion |
| Native reboot | Normal service startup without reopening bootstrap |
| Package upgrade | Existing data preserved and bootstrap not automatically reopened |
| Code reuse | No parallel implementations of shared bootstrap business logic |

Record native test evidence, configuration comparisons, service readiness results and relevant failure-injection results.

### 18. Scope and operational boundaries

Work within the authoritative FreeBSD development tree.

Do not interrupt administrator-controlled Poudriere builds.

Do not modify Gatekeeper's infrastructure PostgreSQL instance, firewall, PKI, DNS or unrelated services.

Do not install experimental packages into production environments.

Do not introduce unrelated application features, architectural replacements or dependency expansions.

Do not regress previously accepted native lifecycle, PostgreSQL, broadcasting-engine or packaging work.

If implementation exposes a genuine architectural conflict with this brief, document the conflict and request a decision before introducing an alternative architecture.

### 19. Deliverables

Provide:

1. Source-referenced reuse and adaptation matrix.
2. Shared native bootstrap implementation.
3. Console-first interactive installation.
4. Unattended initialization support.
5. Configuration-preserving reinstallation.
6. Optional temporary web bootstrap.
7. Existing first-run handover.
8. Native regression and installed qualification tests.
9. Installation, reinstallation and recovery documentation.
10. Incremental commits with clear scope and supporting evidence.

Report remaining blockers and deviations explicitly.

### 20. Final engineering directive

Preserve upstream behaviour wherever applicable.

Replace Docker-specific mechanisms with established native FreeBSD equivalents.

Reuse existing functionality before writing new functionality.

Keep the installation self-contained.

Keep the console fully functional.

Make the web bootstrap optional.

Preserve existing installations.

Do not duplicate business logic.

Do not reinvent the wheel.