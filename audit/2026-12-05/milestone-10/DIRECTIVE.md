# AzuraCast-BSD — Milestone 10
## Native FreeBSD Service Management and Operational Lifecycle

**Authorization:** M10 implementation and focused native qualification.

**Prerequisite:** Accepted M1–M9 baselines.

**Governing document:** The corrected AzuraCast-BSD full engineering brief remains authoritative. This milestone supplements it and does not supersede its architectural decisions.

---

## 1. Objective

Replace the temporary Supervisor-based process-management architecture with a native FreeBSD service-management architecture suitable for eventual production deployment inside a FreeBSD jail.

AzuraCast-BSD must become a proper native FreeBSD application, with predictable startup, shutdown, restart, failure recovery, process ownership and administrative control.

The resulting architecture must support multiple independently operating radio stations without allowing the failure or administrative restart of one station to unnecessarily interrupt another.

Follow the established engineering principle:

**Implement first, qualify incrementally, and perform comprehensive endurance qualification only when the release candidate is feature-complete and frozen.**

---

## 2. Authoritative engineering environment

The FreeBSD working tree remains authoritative:

`bsdbuild:/repos/azuracast-bsd`

All authoritative source modifications, native builds, Git commits and qualification runs must take place on FreeBSD.

The Windows working tree remains the receiving mirror:

`C:\Users\annes\source\repos\azuracast-bsd`

Synchronization must be previewed, performed in the correct direction and verified using SHA-256.

Do not reverse the established synchronization relationship.

Preserve the accepted M1–M9 implementations, original assertions, dependency baselines, qualification artifacts and immutable evidence.

The accepted M9 product implementation is:

`a7f5b2e9b43168366b16a82ddabc807d9392c53f`

The subsequent NFS harness, evidence and synchronization revisions form part of the accepted M9 baseline.

No Git push is authorized.

---

## 3. Architectural constraints

Retain the established production architecture:

- Native FreeBSD, including deployment within a VNET jail.
- PHP/Symfony application backend.
- Native Rust audio engine.
- PostgreSQL database.
- Icecast broadcasting.
- MP3, Ogg Vorbis, AAC and AAC HLS output.
- Existing native storage architecture.
- Valkey, pending a separately justified architectural disposition.
- Standard Lua 5.4 as the future programmable audio-policy language.

Supervisor is temporary qualification infrastructure and must cease to be a required production dependency.

Do not introduce:

- Docker or container orchestration frameworks.
- Linuxulator or Linux virtual machines.
- systemd compatibility layers.
- Liquidsoap as a production dependency.
- A replacement general-purpose process supervisor without demonstrated necessity.
- Unnecessary additional daemons, databases or middleware.
- Deployment-specific hardcoded paths, addresses, hostnames, credentials, certificates or station identities.

The application must not become dependent upon ZFS, NFS, Cloudflare or any particular infrastructure provider.

Apply KISS throughout.

---

## 4. Phase A — Existing lifecycle architecture audit

Before implementing changes, inspect the authoritative working tree and identify every remaining dependency on Supervisor.

Include:

- Application startup and shutdown.
- Station creation and deletion.
- Station startup, shutdown and restart.
- Station configuration changes.
- AutoDJ and native Rust engine lifecycle.
- Icecast lifecycle.
- FFmpeg encoder and HLS subprocesses.
- PHP application workers.
- Scheduled tasks.
- Queue and message consumers.
- Now-playing and synchronization services.
- Maintenance and background processing.
- Application health and readiness reporting.
- Administrative diagnostics.
- Web interface and API operations.
- Installation and deployment assumptions.
- Existing qualification harnesses.

Distinguish between active runtime dependencies, historical upstream implementation, development tooling and accepted qualification artifacts.

Document the actual process hierarchy and ownership relationships.

Identify which component currently has authority to start, stop, restart, monitor or reconfigure each service.

Produce a Supervisor dependency and replacement matrix containing:

| Existing component | Current lifecycle owner | Native replacement | Required privileges | Failure policy | Qualification requirement |
|---|---|---|---|---|---|

Do not assume that every upstream Supervisor-managed process requires a separate native service.

Do not remove Supervisor before understanding and replacing its required functionality.

---

## 5. Phase B — Native service architecture

Investigate and implement the simplest appropriate combination of native FreeBSD facilities.

Evaluate:

- `rc.d` and `rc.subr`.
- `service` and `sysrc`.
- FreeBSD `daemon(8)`.
- Native process monitoring and signal handling.
- Existing Rust engine lifecycle facilities.
- Existing PHP application service-control abstractions.
- Local IPC where justified.

Verify the actual capabilities and semantics of these facilities against the native FreeBSD environment.

Do not assume that Linux process-management semantics apply unchanged.

### 5.1 Service ownership

Define clear ownership boundaries between:

- Operating-system-level services.
- Application-level services.
- Application-managed station processes.
- Station-owned encoder and auxiliary subprocesses.

Each process must have one authoritative lifecycle owner.

Avoid competing restart mechanisms and nested supervision loops.

In particular, distinguish between starting the application service as an administrator and performing ordinary station-management operations through the authenticated application.

The web application must not require unrestricted root privileges, unrestricted `doas`, unrestricted `sudo`, or arbitrary shell-command execution.

### 5.2 Native service entry points

Provide appropriate native service definitions and configuration mechanisms for the AzuraCast-BSD components that require operating-system-level lifecycle management.

Support the appropriate native administrative operations:

- Start.
- Stop.
- Restart.
- Status.
- Enable or disable at boot.

Support reload only where the underlying service genuinely supports safe configuration reloading.

Use native FreeBSD conventions for service names, configuration variables, process ownership and runtime directories.

Do not create permanent production service installations on the build host or in the existing build jail without explicit administrator authorization.

### 5.3 Application-managed station lifecycle

The application must retain its ability to manage individual stations through its authenticated web interface and APIs.

A station must be independently startable, stoppable and restartable without restarting the entire AzuraCast-BSD installation.

Evaluate whether existing application and engine lifecycle abstractions are sufficient or require a narrow native service-control adapter.

If an additional control process is demonstrably necessary, justify its existence before implementation.

Any such component must expose a narrow, authenticated, validated interface rather than a general command-execution facility.

---

## 6. Phase C — Dependency ordering and readiness

Establish deterministic service startup and shutdown ordering.

Inspect the actual dependencies between:

- PostgreSQL.
- Valkey.
- PHP application runtime.
- Application workers and scheduler.
- Station control.
- Icecast.
- Rust audio engines.
- Encoder subprocesses.
- Reverse-proxy or web-serving components.

Do not confuse process existence with operational readiness.

Where applicable, distinguish:

1. Process created.
2. Process alive.
3. Control interface available.
4. Authentication functional.
5. Required dependencies available.
6. Application operational.
7. Station broadcasting.
8. Output independently decodable.

A running PID alone must not cause the application to report a station as healthy.

Use bounded readiness checks rather than arbitrary fixed startup sleeps.

Dependency failures must produce actionable diagnostics.

A missing dependency must not create an uncontrolled restart loop or prevent an administrator from stopping the affected service.

Station-specific storage unavailability must preserve the accepted M9 behaviour rather than unnecessarily prevent the entire application from starting.

---

## 7. Phase D — Process lifecycle correctness

Implement and verify deterministic lifecycle semantics.

### 7.1 Startup

Ensure that repeated startup requests cannot create duplicate processes, conflicting listeners, duplicate schedulers or competing station engines.

Handle:

- Already-running services.
- Stale PID files.
- PID reuse.
- Missing runtime directories.
- Invalid configuration.
- Unavailable dependencies.
- Occupied ports.
- Partial startup failures.
- Interrupted startup.

PID files must not be treated as sufficient proof of process identity.

Validate configuration before replacing a functioning configuration or disrupting a healthy service.

### 7.2 Shutdown

Implement bounded and orderly shutdown.

Preserve accepted engine shutdown semantics, including M7 emitted-frame timing and M8 durable feedback handling.

Where appropriate:

- Stop admitting new work.
- Complete or explicitly abandon bounded in-flight operations.
- Flush durable state.
- Terminate owned child processes.
- Release listeners and runtime resources.
- Remove or reconcile stale runtime state.

Do not terminate unrelated processes through broad name-based matching.

Escalation from graceful termination to forced termination must be bounded, documented and restricted to verified owned processes.

### 7.3 Restart

Ensure that restart operations do not create overlapping service instances or duplicate station engines.

Preserve the accepted distinctions between graceful restart, crash recovery and administrative shutdown.

An intentional station stop must not be interpreted as a crash requiring automatic restart.

### 7.4 Crash recovery

Implement appropriate bounded recovery policies.

Include:

- Unexpected process exit.
- Repeated startup failure.
- Child-process failure.
- Stale runtime state.
- Failed configuration activation.
- Temporary dependency unavailability.

Use bounded backoff and observable failure states.

Do not allow uncontrolled respawning or CPU-intensive restart loops.

Do not claim that restarting a process automatically restores the application to a correct operational state.

---

## 8. Phase E — Station isolation

Station independence is a hard architectural requirement.

The failure, shutdown or restart of station A must not unnecessarily interrupt station B.

Preserve independent:

- Station process ownership.
- Audio preparation and playback.
- Encoder subprocesses.
- Icecast mounts and applicable service boundaries.
- HLS delivery.
- Configuration.
- Storage access.
- Playback history.
- Administrative control.

Retain the existing accepted architecture where it already satisfies these requirements.

Do not introduce additional per-station processes merely for architectural symmetry.

Explicitly document any intentionally shared infrastructure and its failure domain.

Do not claim station isolation against the failure of a shared dependency unless the corresponding behaviour has actually been demonstrated.

---

## 9. Phase F — Application and administrative integration

Replace active Supervisor-specific application control paths with native lifecycle interfaces.

Preserve the existing application-facing behaviour wherever practical.

Review:

- Station start, stop and restart controls.
- Configuration-change activation.
- Administrative service status.
- Station health indicators.
- API responses.
- Background job lifecycle.
- Error reporting.
- Recovery diagnostics.

Ensure that existing station ownership and authorization checks remain enforced.

Administrative lifecycle operations must not provide a pathway for:

- Arbitrary command execution.
- Arbitrary executable selection.
- Unvalidated command arguments.
- Cross-station process control.
- Unauthorized service restarts.
- Privilege escalation.
- Access to another station's credentials or private runtime state.

Preserve M6 security boundaries.

Use structured arguments and validated identifiers rather than interpolated shell commands.

Avoid exposing privileged native service-management capabilities directly to the PHP web process.

---

## 10. Phase G — Operational diagnostics

Provide useful, structured and bounded operational diagnostics.

An administrator must be able to determine:

- Whether a service is intentionally stopped.
- Whether startup is pending.
- Whether a dependency is unavailable.
- Whether configuration validation failed.
- Whether a service crashed.
- Whether recovery is being attempted.
- Whether restart limits have been reached.
- Whether a station is broadcasting.
- Whether a station is operating in a degraded or fallback state.

Distinguish service health from station audio health.

Use appropriate native logging facilities and existing application diagnostics.

Define log ownership, permissions and rotation requirements.

Do not log credentials, authentication tokens, private keys or sensitive connection details.

Avoid unbounded logging during repeated failures.

Provide actionable diagnostics without requiring an administrator to inspect internal process-management implementation details.

---

## 11. Phase H — Supervisor retirement

Supervisor may remain temporarily available for comparative qualification and historical baseline reproduction.

It must not remain an active production requirement after M10.

Demonstrate that the new native lifecycle path operates without a running Supervisor instance.

Identify and disposition:

- Supervisor-specific PHP services.
- Supervisor configuration generation.
- Supervisor RPC interfaces.
- Supervisor environment assumptions.
- Supervisor startup scripts.
- Supervisor-specific health reporting.
- Supervisor production dependency declarations.

Preserve historical upstream and accepted qualification evidence where required.

Do not delete or rewrite accepted evidence merely because it references Supervisor.

If a complete retirement cannot be achieved within M10, document the precise remaining dependency, its cause and proposed resolution. Do not silently declare retirement complete.

---

## 12. Storage and audio constraints carried forward from M9

Preserve the accepted native storage architecture.

In particular:

- Missing declared mountpoints must not be mistaken for empty libraries.
- Catalogue and playlist identities must survive storage interruption.
- Incomplete transfers must not replace valid destination files.
- Independent stations must remain independent during station-specific storage failures.
- Native storage paths and mountpoints must remain configurable.

M9 established actual administrative NFSv4.1 detach/attach recovery.

It did not establish recovery from indefinitely stalled hard-NFS kernel I/O or physical network failure.

M10 service-management design must explicitly account for the possibility that a storage-dependent process cannot respond promptly to termination or readiness requests.

Do not assume that a userspace timeout can interrupt every blocked kernel filesystem operation.

Investigate and document the lifecycle implications, containment boundaries and recovery options.

Do not introduce a broad storage or audio architecture redesign in M10.

Carry forward the existing obligations for bounded decoded PCM preparation, native live recording, representative long-form mixed-codec workloads and production storage resilience.

If a newly demonstrated lifecycle defect requires a narrowly scoped repair, document it and qualify it.

---

## 13. Native qualification

Perform focused qualification on FreeBSD.

Use isolated application instances, disposable databases, private runtime directories, unprivileged accounts and the existing authorized qualification infrastructure.

No access to production PostgreSQL, production stations or valuable NAS media is authorized.

No privilege escalation or host configuration modification is authorized.

If a native service operation requires administrator intervention, stop and provide the exact command, purpose, expected result and recovery procedure.

### 13.1 Lifecycle qualification

Demonstrate:

- Clean startup without Supervisor.
- Clean shutdown.
- Repeated startup and shutdown.
- Duplicate-start prevention.
- Correct process ownership.
- Stale PID handling.
- Safe handling of invalid configuration.
- Startup failure rollback or explicit degraded state.
- Port-conflict handling.
- Bounded restart behaviour.
- Crash recovery.
- Intentional stop without automatic resurrection.
- Dependency unavailability and restoration.
- Child-process cleanup.
- Accurate readiness and status reporting.

### 13.2 Actual application integration

Exercise the actual PHP application, PostgreSQL, required background services, Rust audio engine, Icecast and encoder processes.

Do not substitute mocked lifecycle responses for the final native integration qualification.

Demonstrate application-driven station management without Supervisor.

Include authorized and unauthorized administrative operations.

### 13.3 Actual two-station broadcasting

Operate at least two independent stations through the new native lifecycle architecture.

Use actual decoded listeners.

Demonstrate:

- Both stations start and broadcast.
- Station A can be stopped independently.
- Station B remains audible.
- Station A can be restarted and returns to its own audio.
- Unexpected station A process termination is correctly detected and handled.
- Station B remains operational during station-specific recovery.
- Playback history remains correctly attributed.
- No unintended duplicate engines or encoders remain.
- All owned processes are cleaned up after final shutdown.

Preserve the accepted M4 codec and output compatibility baseline.

Exercise MP3, Ogg Vorbis, AAC and AAC HLS through the relevant focused controls.

Do not claim acoustic continuity during a deliberately terminated station engine.

### 13.4 Relevant accepted regression controls

Run the relevant existing controls covering:

- M1 engine lifecycle.
- M2/M3 storage safety.
- M4 native broadcasting.
- M5 application integration, scheduling and recovery.
- M6 security and authorization.
- M7 timing and playback semantics.
- M8 durable feedback and history.
- M9 storage and mount protection.

Preserve original assertions.

Distinguish earlier-candidate evidence from final exact-source qualification.

Any failed control must be investigated, documented and dispositioned rather than hidden or weakened.

### 13.5 Resource observations

Record focused observations of:

- Process counts.
- CPU consumption.
- Resident memory.
- Open file descriptors.
- Restart frequency.
- Shutdown latency.
- Startup and readiness latency.
- Residual processes and listeners.

These are focused lifecycle observations, not proof of sustained production resource stability.

Do not initiate extended endurance runs.

---

## 14. Explicit exclusions

M10 does not authorize:

- Lua embedding or implementation.
- Liquidsoap language compatibility work.
- Audio graph redesign.
- Native live recording implementation.
- Broad audio memory architecture redesign.
- Full production packaging.
- Installation or upgrade workflow implementation beyond what is necessary to establish the service architecture.
- Production deployment.
- Physical NAS outage testing.
- Global NFS service interruption.
- Destructive storage testing outside the dedicated fixtures.
- Unrelated feature development.
- Extended endurance qualification.
- Git push.

M11 will address production packaging, installation, upgrades and recovery.

M12 and subsequent authorized feature-completion work will address remaining functionality and release-candidate preparation.

The final seven-day uninterrupted endurance qualification remains deferred until the feature-complete release candidate is frozen.

---

## 15. Required deliverables

Produce:

1. Supervisor dependency and replacement audit.
2. Native FreeBSD service architecture document.
3. Process ownership and dependency diagrams.
4. Native service definitions and lifecycle implementation.
5. Application lifecycle integration.
6. Security and privilege-boundary analysis.
7. Operational diagnostics and recovery documentation.
8. Native lifecycle qualification harnesses.
9. Actual two-station decoded broadcasting evidence.
10. Relevant accepted regression results.
11. Supervisor retirement disposition.
12. M11 packaging and installation handoff requirements.
13. Updated outstanding engineering and qualification obligations.
14. Reproducible commands, dependency versions, source revisions and binary hashes.
15. Final M10 review document.
16. Previewed and SHA-256-verified Windows synchronization receipt.

Maintain the established audit structure and evidence conventions.

Document observed failures, implementation repairs and qualification corrections transparently.

---

## 16. Acceptance criteria

M10 is eligible for acceptance when:

- The native application operates without Supervisor as an active runtime dependency.
- Process ownership and service lifecycle boundaries are explicit.
- Startup, shutdown, restart and crash recovery are deterministic within documented limits.
- Station-specific lifecycle operations preserve independent station operation.
- Application administrative controls remain functional and properly authorized.
- Required privileges are narrowly bounded.
- Operational readiness and diagnostics are accurate.
- Relevant accepted M1–M9 controls remain intact.
- Actual native two-station broadcasting qualification passes.
- No uncontrolled restart loops or unexplained residual owned processes remain.
- Remaining limitations are explicitly documented.
- FreeBSD commits and the receiving Windows mirror are verified.

Do not confuse milestone acceptance with production readiness.

---

## 17. Execution and review gate

Proceed in small, coherent engineering phases.

Commit independently reviewable changes on authoritative FreeBSD.

Where architectural uncertainty exists, inspect and demonstrate the actual behaviour before committing to a design.

Do not invent infrastructure requirements to accommodate an implementation.

If a genuinely necessary architectural decision conflicts with the governing brief, stop and request clarification.

At completion:

- Stop all disposable qualification services.
- Preserve evidence.
- Report exact implementation and evidence revisions.
- Preview and verify Windows synchronization.
- Provide the complete M10 review.
- Stop at the M10 review gate.

Do not begin M11, Lua implementation or production deployment without explicit authorization.

---

**Gig authorized.**

Native FreeBSD. Minimal moving parts. Clear ownership. Predictable recovery. No unnecessary privilege. No unnecessary complexity.

No Konpeki Plaza engineering, Jackie.

One milestone at a time, done properly.