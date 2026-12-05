# Portable contracts and engineering order after M6

5 December 2026. Proposal for review; no subsequent milestone is started.
The corrected directive and accepted baselines remain in force. PHP/Go/Rust selection
remains a separate decision gate. Security fixes continue in the existing implementation.

## Contracts to retain under any backend

| Contract | Retain | Implementation-specific detail to reconsider |
| --- | --- | --- |
| Authority and delegation | Authenticate before mutations; enforce action and station authority; distinguish global relay administration; prevent higher-privilege API-key delegation under the established policy. Denials must leave persisted state unchanged. | PHP middleware/controller classes and serializer groups are not the contract. Reassess all delegation semantics explicitly in any replacement. |
| Independent/shared libraries | Station ownership and explicit storage-location sharing; playlist ownership is separate from physical storage sharing. Podcast storage sharing is explicit. On-demand eligibility belongs to the requested station. | Do not infer universal cross-station access from a shared storage ID. |
| Canonical identity and proxies | Sensitive recovery links use administrator-configured canonical origin. Forwarded metadata is trusted only from configured actual peers whose edge overwrites client headers. Reset preserves 2FA and incomplete authentication. | Environment loader and web framework may change; the trust boundary and negative cases remain. |
| Outbound HTTP | HTTP(S)-only policy, validated resolved addresses, connection-time pinning, no redirect/proxy bypass. Deliberate private services require global administrator policy. | cURL/Guzzle are this implementation. A replacement needs equivalent resolver/connection behavior, not merely an initial URL regex. |
| Files and configuration | Normalize before IO; match exact directory boundaries, escape query wildcards, encode download path segments, reject unsafe service environment values. Unavailable storage never means intentional deletion. | Filesystem adapters and temporary Supervisor formatting can change. Preserve missing-mount/catalog safeguards and explicit intentional-empty behavior. |
| Queue/history | PostgreSQL transactions/constraints govern claim identities, station ownership, feedback receipt deduplication and acknowledgement after committed mutation. Repeated callbacks do not create duplicate history. | Preserve tested semantics without copying ORM lifecycle assumptions or adding another synchronization system. |
| Playback and metadata | Distinguish selection, expected time, claim, cue, actual sample playback, feedback acknowledgement and public publication. Audio evidence establishes audibility. | The inherited five-second display offset is not an authoritative native timing contract. |
| Feedback failure | Bounded retry/admission, durable replay, visible expired/undeliverable outcomes and safe reconciliation; never promise exactly-once physical playback. | Defaults 300 seconds / 64 entries remain unchanged until M8 defines and tests an explicit operational policy. |
| Export/input safety | Metadata remains data in CSV/playlists/configuration; valid operations continue while separators/formulas cannot gain control meaning. Malformed artwork cannot cycle the worker indefinitely. | PHP CSV/image helpers are replaceable; round-trip and failure behavior are portable. |
| Dependencies | Pinned sources, source-backed advisory dispositions, reproducible native artifacts and hash verification. Backported packages retain their true provenance and visible scanner matches. | Composer/Cargo/package scanners each cover only their own inputs. No single clean scan certifies the product. |

The native PostgreSQL constraints, Rust engine repairs, decoded-listener controls, protocol
fixtures, negative HTTP cases, storage identifiers and immutable evidence are reusable.
Keep the legacy functional assertions as requirements/evidence; repair only necessary
fixture boundaries until the backend decision. Do not reproduce an assertion's inherited
implementation assumption when it conflicts with a newly defined product contract.

## Ordered engineering work

1. **M7 — native temporal/playback contract.** Preserve qualified resampling/sample
   accounting. Define sample/monotonic clocks, pacing, transitions and authoritative
   playback/metadata timestamps. Measure the inherited display adjustment; justify it
   with actual listener behavior or replace it with a defined contract. Use short,
   deterministic PCM and real listener tests. HLS buffered duration is not acoustic time.
2. **M8 — feedback durability and reconciliation.** Retain transactions/acknowledgements;
   implement bounded visible dispositions for expiry, full outbox and storage-admission
   failures, with identifiers/evidence sufficient for safe reconciliation. Test lost
   acknowledgements, process restarts and outages beyond retry lifetime without silently
   increasing limits or fabricating playback.
3. **M9 — storage isolation/staging/recovery.** Reuse existing storage-location/sharing
   mechanisms. Complete remote staging, nested-mount availability, partial-file ownership
   and restoration. Qualify station isolation, missing mounts and host-created symlink
   boundaries. Infrastructure-dependent mount tests need a separate administrator setup.
4. **Portable native dependency/package work.** Retain the qualified Icecast repair and
   reproducible overlay. Convert corrected dependency sources/backports into native
   package artifacts with honest versions/provenance and repeatable tests. This work is
   useful under every backend; avoid substantial application-specific packaging until
   the feasibility study is reviewed.
5. **M10/M11 backend-dependent integration.** Native rc.d/process ownership, lifecycle
   wiring, integrated installation, configuration, upgrade and administrative recovery
   remain necessary. Final application-service/package choices wait for the backend
   decision; temporary Supervisor is not approved as permanent production architecture.
6. **M12 — supported feature completion and reproducible release candidate.** Explicitly
   include grouped playlists/group-slot semantics and compatible status fields uncovered
   by this review, plus native recording, remote staging, actual application-authenticated
   live broadcasting, supported UI/public/API functionality and bounded file processing.
   Do not copy grouped PHP algorithms wholesale merely because upstream has them.
7. **Frozen release-candidate qualification.** Only after feature completeness/stability:
   staged endurance, long-form/mixed-codec workloads, capacity, memory/cache/DB plateaus,
   long failures, complete security/deployment qualification and final seven-day run in
   the separate environment described in `RELEASE-QUALIFICATION-PLAN.md`.

Security remains active throughout these work packages. The advisory without usable
public detail remains a named external-information blocker. New reachable defects receive
narrow repairs and native controls; neither architecture deliberation nor release soak
plans justify delaying known fixes.

Stop at M6 review. The M7–M12 sequence is provisional, subject to the backend feasibility
study. No backend rewrite, production deployment or infrastructure work is authorized.
