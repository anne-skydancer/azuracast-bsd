# Remaining implementation work and proposed execution order

Status: 4 December 2026, following the revised M5E directive. FreeBSD is authoritative;
Windows receives previewed, hash-verified mirrors. Accepted milestone commits and their
immutable evidence remain valid within their documented scope. This roadmap is a proposal
for review, not authorization to begin the next engineering milestone.

## Classification

- **Defect:** a demonstrated incorrect behavior or a matched dependency security finding.
- **Missing implementation:** required behavior or an operational contract not yet provided.
- **Qualification:** behavior may exist, but the stated evidence has not established it.

Do not treat a qualification gap as proof of broken functionality, or a passing isolated
control as proof of complete product functionality. Keep security work active throughout
all milestones; do not defer it wholesale to release qualification.

## Completed or preserved by M5E

| Area | Disposition |
| --- | --- |
| Foundational engine correctness | Retain accepted task ownership, bounded live ingress, sample accounting, resampling, skip/metadata responsiveness and process cleanup. Full Rust/process controls remain regression controls; do not restart the original investigations. |
| Storage catalog protection | Preserve the accepted unexpectedly-empty/unavailable-storage guards and explicit intentional-empty workflow. Native task/reference tests and PostgreSQL-integrated local storage controls remain valid. |
| PostgreSQL | Sole production backend; frozen baseline plus additive migrations, existing-user preservation and backup/atomic restore controls retained. No historical MySQL translation or transitional database expansion. |
| Application broadcasting | Preserve the qualified PHP scheduler → PostgreSQL queue → authenticated callbacks → native engine → decoded listener → feedback/history → public API path. Scheduling, requests, station ownership and explicit library sharing remain protected. |
| Lifecycle correctness | Retain queue claim identity/recovery, feedback acknowledgement and replay contract, invalid-config preflight, readiness distinctions, HLS sequence repair and qualified Icecast shutdown repair. |
| M5E security repairs | Deny API-key operator escalation to super-administrator authority; return a proper not-found response for an absent target user. Update vulnerable Composer/Rust lock entries within existing manifest constraints and verify the resulting profile. |
| M5E test repair | Replace three invalid mocks of the final Station class with real Station instances. All existing assertions remain unchanged. |
| Icecast overlay implementation | A native generator materializes the accepted source repair into a pinned ports overlay with a distinct PORTREVISION. Generated patch output matches the accepted repaired source. This does not constitute a completed package build or deployment. |

## Proposed engineering order

| Order | Work package | Type and concrete implementation outcome | Focused acceptance evidence |
| --- | --- | --- | --- |
| **M6 — Security parity closure** | Resolve applicable upstream authorization, external-input and operational-safety differences, beginning with high-impact reachable paths. Refresh the known affected native dependency profile privately. | Defects / implementation gaps. Use the 38-row advisory ledger and 17-commit operational ledger as work queues. Prioritize user/API delegation, cross-station ownership, profile/configuration permissions, SSRF including redirects, file access and CSV exports. A runtime exclusion requires review of shared PHP inputs and the native replacement. | Actual middleware tests with restricted users, independent/shared libraries and invalid foreign identifiers; unchanged authorized operations; affected dependency audits and targeted native regressions. Confirm code behavior rather than infer security parity from a release tag. |
| **M7 — Native temporal and metadata contract** | Specify and implement authoritative sample accounting, clock/pacing rules, transition boundaries, expected versus actual playback times and publication semantics. | Implementation gaps and any reproduced timing defects. Preserve passing resampling and monotonic pacing repairs. Reconcile native transition windows, cue/skip behavior and station configuration without redesigning the engine. Treat the inherited five-second display adjustment as an explicit decision requiring calibration. | Short deterministic PCM/frame-count and mixed-rate tests, decoded transition/audio evidence and actual callback/history/API timestamps. Test zero/nonzero fades and interruptions separately. Do not equate HLS burst delivery with elapsed acoustic time. |
| **M8 — Feedback reconciliation completion** | Provide an actionable bounded disposition for expired, rejected and undeliverable playback events. | Missing implementation. Current durable retry/transactional receipt behavior is retained; expiry currently logs reconciliation required and removes pending data, so automatic reconstruction is not established. Define which identifiers/evidence survive expiry, operator visibility and safe reconciliation rules. | Targeted expiry/storage-admission/full-outbox tests; lost acknowledgements and restart replay; no duplicate or unauthorized history mutation; no fabricated acoustic timestamps or exactly-once physical playback claim. Keep defaults 300 seconds / 64 records unless an explicitly bounded configurable policy is justified and tested. |
| **M9 — Storage staging and recovery** | Complete supported remote staging, availability boundaries, temporary-file ownership/cleanup and nested-mount recovery. | Missing implementation / qualification. Reuse upstream storage-location entities/adapters, PHP copy callback and explicit sharing. Preserve local storage protection. Treat unavailable storage as unavailable, never as intentional deletion. | Adapter-specific disposable service tests, interrupted/partial download cleanup, concurrent staging, path/ownership restrictions, restoration and independent station operation. Real mount changes require separately authorized infrastructure; directory/permission simulations do not establish ZFS/nullfs mount qualification. |
| **M10 — Native service management** | Replace temporary Supervisor integration with native FreeBSD process/service ownership behind existing application lifecycle operations. | Missing implementation. Reuse rc.d/daemon and existing authenticated engine controls/readiness; avoid another general supervision framework. Preserve configuration preflight, queue/outbox persistence and child cleanup. | Staged unprivileged start/stop/restart and failure controls; process identity/ownership, PID reuse resistance, exit status, readiness, encoder cleanup and independent stations. Remove Supervisor only after equivalent behavior is established. |
| **M11 — Packaging, installation and recovery** | Produce native packages and finish integrated installation, configuration, upgrade and administrative recovery. | Missing implementation / qualification. Build the Icecast overlay or adopt a verified upstream correction; bundle reproducible engine/application/vendor artifacts. Preserve PostgreSQL-first jail-local defaults and optional external storage. Production installation must not compile or resolve Composer/Cargo dependencies. | Clean-builder package logs, dependency/ABI/provenance checks, correct prefix/ownership, no private cache paths in artifacts, staged install/upgrade/rollback, migrations and backup restore, public URL/TLS/proxy configuration and recovery. No system package or production infrastructure changes are authorized by M5E. |
| **M12 — Feature completion and release candidate** | Close remaining supported application and broadcast features, then freeze a reproducible candidate. | Missing implementation / qualification. Include actual application-authenticated live-DJ broadcasting and recording delivery, administrative/public UI parity, supported codecs/channel layouts, bounded file-processing/resource contracts, branding/public URLs and reverse-proxy behavior. Current file playback still retains whole tracks; choose an incremental repair only after targeted measurements demonstrate the required bounds. | Focused native feature tests and actual listener evidence. Restore the legacy functional test infrastructure without weakening assertions. Identify unsupported features explicitly rather than silently removing them. Freeze source, build inputs, dependency versions, package artifacts and an applicability ledger. |
| **Release-candidate qualification** | Comprehensive qualification after feature completeness and stabilization. | Qualification only. This is the appropriate gate for staged one-hour, six-hour and 24-hour runs, representative long-form music and mixed codecs, memory/cache/DB plateaus, capacity, long failures and final security/deployment qualification. | Reproducible candidate artifacts and workloads; audio correctness and continuity, resource allocation versus retention, expiry, failure recovery and capacity measurements. Progress between stages only when the preceding evidence supports it. |

Security fixes should enter whichever work package owns the affected behavior, with a
focused regression. M6 is the immediate priority because the dependency and upstream
applicability work has identified concrete security follow-up, not because security stops
after that work package.

## Specific unresolved contracts and limits

### Temporal behavior

`backend/src/Entity/SongHistory.php::PLAYBACK_DELAY_SECONDS` is inherited from upstream
and set to five seconds. Its comment describes expected delay between history registration
and listener reception. `backend/src/Entity/Api/NowPlaying/CurrentSong.php::update()`
**adds** that constant to wall-clock elapsed time and clamps at track duration; it does
not change emitted samples. Native feedback now carries an issue time, so a universal
five-second correction has not been established for the native pipeline.

For an eight-second item the displayed elapsed counter begins roughly five seconds ahead
of unadjusted time since the recorded start and can reach its duration clamp after roughly
three seconds. This is a consequence of the display formula, not a measured five-second
acoustic delay. The accepted 5D evidence separately records claims, feedback issue times,
decoded listener arrivals, history and completed API publication. Its HLS decoded duration
includes buffering/burst effects and must not be used as evidence of accumulated drift.
Preserve that evidence; implement and test the temporal contract in M7 instead of treating
another long run as a fix.

### Feedback and failed preparation

`engine/src/feedback_store.rs` and `engine/src/callbacks.rs` establish bounded durable
retry; PostgreSQL receipts and queue identities prevent replayed history mutations.
Expiry and admission exhaustion require reconciliation, but durable event accounting and
operator reconciliation tooling are not complete. A failed media preparation may leave an
unplayed claim while the engine plays an admitted fallback and advances. Storage restoration
does not interrupt already admitted audio or promise replay of every missed selection.
These are engineering contracts to complete, not reasons to extend retry windows silently.

### Native service and installation boundaries

`freebsd/webapp/rc.d/azuracast` still starts the temporary Supervisor arrangement;
`backend/src/Radio/AbstractLocalAdapter.php` and `backend/src/Radio/Configuration.php`
remain coupled to it. Native rc.d replacement must preserve their qualified external behavior.
The existing integrated scripts and staged-default tests are useful implementation, but
cross-account permissions, package upgrades, actual jail boot and administrative recovery
are not established by those tests alone.

### Tests and security

The legacy functional suite has inherited fixture/bootstrap failures, including assignment
to the readonly API-key comment property and a setup-page assertion without a title element.
Its assertions are retained; its failure is not a passed native functional suite and is not
proof that every corresponding production feature is broken. Current actual-middleware
broadcast/authentication controls remain independently useful. Repair the fixture/runtime
boundaries and investigate the setup response before drawing broader conclusions.

Composer/Rust package findings remediated by M5E do not establish complete security parity.
Known native package-feed matches and advisory/source-review gaps remain immediate engineering
work. Qualification of browser/UI behavior, native TLS, external reverse-proxy trust and the
frontend dependency set remains separate. No production readiness, permanent Supervisor use,
audio graph redesign, scripting-language selection or encoder replacement is approved here.

## Review recommendation

Accept or revise the consolidated results and this ordering, then authorize **M6 — Security
parity closure** as a bounded next implementation milestone. Its initial deliverable should
be a prioritized, source-backed set of reachable authorization/input defects and a fixed
private native dependency profile, with targeted tests for each repair. Follow it with the
native temporal contract rather than additional endurance stages of intermediate builds.

**Stop after M5E for review.** No subsequent engineering milestone is begun by this roadmap.
