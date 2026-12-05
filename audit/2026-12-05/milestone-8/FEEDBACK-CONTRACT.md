# M8 playback reporting and reconciliation contract

## Scope and clocks

The accepted M7 timeline is unchanged. `engine/src/timeline.rs` commits 44,100-Hz emitted source/output frames. An occurrence is `v1.boot_ms.random128:counter`; an event is `v1.creation_ms.same_nonce.sequence`. These existing formats remain in use. The feedback **body** is version 2; the `v1` identifier spelling is not a body-version tag. Sequence is causal within one engine execution, including fresh reconciliation carriers. Calendar observations are observations, not causal ordering or acoustic elapsed time. Overlapping sources retain distinct positions and occurrences. There is no five-second display correction or three-second SSE delay.

Selection, persistent queue claim, preparation, emitted commencement, application commit, HTTP acknowledgement and public publication are separate facts. No queue claim or selected/prepared file establishes broadcast. Physical exactly-once playback is not promised.

## Producer, journal owner and network worker

`feedback.rs::send_playback` offers an immutable event to `reporting.rs::Reporter` using `try_send`. This is **offered/in-memory admission**, not durable admission. The renderer does not perform journal filesystem operations or await PostgreSQL, HTTP, retries or reconciliation. Payload serialization remains bounded CPU work. A detached native thread exclusively owns each station journal; a separate Tokio task performs HTTP. Standard local file locking prevents two journal writers. No broker, additional service or dependency was added.

**Durable admission** is successful bounded snapshot serialization, private temporary-file write, file fsync, atomic rename and directory fsync. Only then may a record be delivered. A process killed before that boundary can lose offered events. Counters/range envelopes for rejected offers become durable only when the owner next saves; a kill or unrecoverable disk failure before that save has an explicitly unknown tail. This design does not claim that every emitted frame has a durable event.

An attempt is not an acknowledgement. Only the authenticated application's HTTP 200 / JSON `true` acknowledges committed processing or an explicit retired/unrecoverable disposition. False, non-200, transport loss, timeout or malformed JSON retries. Lost acknowledgements may repeat committed processing; PostgreSQL receipts make that idempotent. Local acknowledgement removal is also persisted; a kill before its save may replay an already committed event safely.

The existing legacy store/worker routines remain for compatibility controls; production startup uses the new owner. Startup does not block the control listener or audio task on disk/HTTP replay. New application queue claims wait behind prior-execution recovery; fallback/live and responsive controls remain available. This prevents a new boot reclaiming programming before retained old playback is reconciled. A new boot is a distinct execution and cannot resume the old occurrence identity.

## Bounds and rationale

| Resource | Bound / operational meaning |
|---|---|
| Renderer-to-owner offers | 64, nonblocking; full/oversize offers contribute to a bounded loss envelope |
| Producer payload | 16 KiB, as in the accepted producer |
| Full pending records | 64 per station; ordinary records retain 300-second creation-time lifetime |
| Serialized full record/carrier | 20 KiB |
| Compact occurrence summaries | 512 per station, oldest evicted explicitly; latest observation plus retained commencement, last checkpoint and uncertainty |
| Execution notes | 16 per station; eviction marks older history unknown |
| Journal snapshot | 16 MiB; atomic replacement may need another 16 MiB temporarily, plus the lock file and bounded M7 import files |
| Legacy import | At most 64 files, 20 KiB each; originals removed only after the new snapshot is durable |
| Network concurrency | One request per station |
| Successful delivery cadence | At least 100 ms between attempts (less than 10 successful requests/second before HTTP overhead) |
| Failure backoff | 250 ms increments, capped at five seconds; request deadline also bounded by remaining retry lifetime |
| Local position checkpoint | Approximately one second, outside the renderer; reporting pulse approximately ten monotonic seconds |
| Application v2 receipts | At most 4,096 per station, normally 300 seconds after receipt, pruned transactionally |
| Station reporting book | 16 execution entries, each with fixed-size observations/counters and retirement fence |
| History | Existing application history retention remains independent; inherited retention configuration, including its unlimited opt-out, is not replaced |

The accepted short-track workload measured **3.1693 events/second**: 64 full records cover about **20.19 seconds**, and 300 seconds would produce about **950.8 events / 475 occurrences**. Thus 512 compact occurrence slots cover that measured nominal retry interval with about 7.7% headroom; metadata floods or faster tracks can exhaust them and are explicitly not guaranteed lossless. Normal workload was about 0.671 events/second. Full details are in `M7-EVENT-MEASUREMENTS.json`. Crossfades overlap two occurrences; they do not inherently add lifecycle phases. Skips substitute interruption; live packet boundaries do not each create occurrences, while metadata or true emitted gaps can add phases.

At the bounded successful delivery cadence, at most about 3,000 acknowledgements arrive in a nominal 300-second window; 4,096 receipt slots add recovery/concurrency margin. Direct clients exceeding that rate can force earlier causal retirement, not unbounded receipt growth. Expired receipt hashes are not kept forever: a per-execution `retired_through` fence prevents their old sequences mutating history. Exact-payload conflict detection applies while a receipt exists. After retirement, acknowledgement means retired disposition, not a renewed guarantee about payload equality. A fresh carrier can still reconcile retained original evidence using its occurrence identity and causal phase rules.

Ordinary replay is bounded by creation age plus a per-process monotonic deadline. Restarts have no portable persistent monotonic clock; elapsed downtime is bounded using calendar creation time, with the documented skew window. A clock rollback across shutdown cannot prove elapsed downtime. Calendar uncertainty in recovered observations is exposed and not presented as a precise public playback time. No retry-window expansion or exactly-once promise is implied. Carriers are fresh delivery events for older retained observations, not a refresh of the original event's lifetime.

## Version 2 body and acknowledgement

Ordinary source events include station identity, M7 `playback` fields (`version: 2`, occurrence, kind, source, sample rate, output/source positions, duration/cue frames, calendar observation), existing media/playlist/queue/request identifiers and metadata. The retained `evidence` commencement proof accompanies later events where available. Source phases are started, interrupted, resumed, metadata and completed. A completed occurrence never reopens. An interrupted occurrence reopens only on explicit emitted-audio resume, not a metadata observation.

A bounded `reporting.version: 2` carrier may contain one original event, retained commencement proof, last emitted-position checkpoint, source-terminated flag, loss envelope and one relevant execution note. It uses the same endpoint, authentication, event identity format, station lock and Boolean acknowledgement. It is not a new service/protocol transport. Nested carriers are forbidden. Legacy original bodies are preserved byte-semantically under existing IDs, so receipt hashes are not changed by import. Known accepted M7 commencement timestamps are preserved when converted; missing original start-frame evidence is not fabricated.

Counts for unadmitted events, expired delivery records, capacity compactions and evicted occurrence summaries are monotone within an execution. First/last sequence bounds are **an envelope containing affected delivery sequences**, not a claim that every interior sequence is missing. Compaction can preserve occurrence endpoints while losing intermediate phase detail. Expiration drops the ordinary full record, not its retained occurrence summary. Summary and execution-note eviction leave bounded loss/unknown markers. Loss of the journal itself cannot be reconstructed as known playback.

## PostgreSQL merge and ownership

`FeedbackCommand.php` / `NativePlaybackFeedback.php` lock and refresh the authenticated station row. Receipt lookup/hash checks, native history merge, queue-played mutation, station reporting book and acknowledgement receipt commit in one transaction. A failure rolls back history and receipt together. Station-scoped occurrence uniqueness and accepted transactional queue-claim/ownership protections remain. Media ownership follows configured storage locations, so intentionally shared libraries remain valid; foreign station queues, playlists, requests and unauthorized media remain invalid. Recovery never substitutes a foreign reference for missing evidence.

Source sequence, not calendar timestamp, determines latest phase. Completion can precede delayed commencement: a partial row is created with nullable `engine_started_at`, and later start evidence fills it without changing completion. The old required `timestamp_start` column may then be an observation placeholder; version-2 public timestamps use only the explicit native start field. Queue, source and ownership identifiers cannot be changed by later evidence. Duplicate and stale callbacks cannot reopen completion or rewind current publication.

If extended retention has removed references needed to create a row, recovery records a bounded `retained_reference_unavailable` disposition, a causal watermark and last unavailable occurrence/event. It creates no invented history and does not retry that impossible reconstruction indefinitely. Its counter is conservative for out-of-order lower sequences; it is not an exact inventory of all lost physical playback. Surviving references are still checked for ownership. Such evidence is unrecoverable without independent retained data.

## Termination, positions and publication

A killed execution has no exact final emitted frame event. Its last durable checkpoint is a **last confirmed** position, not a fabricated final position or completion timestamp. Boot replay marks the prior unclean tail; a subsequent authenticated queue registration supersedes the old execution. The station status endpoint may also mark confirmed Supervisor process death; an unavailable Supervisor or STARTING process is not proof of death. Supervisor remains temporary qualification infrastructure.

An observed disappearance from the current source snapshot may terminate that source's reporting without declaring the entire execution dead. A retained finite endpoint can establish a final source position while its calendar end time remains unknown. Clean terminal source events establish confirmed endpoints. Public current playback requires a matching live authoritative engine snapshot; obsolete history is retained as `last_confirmed_playback`, not published as currently playing. History/API diagnostics distinguish unknown start, uncertain calendar observation, unknown final position/end time, reconciled endpoints and missing intermediate detail.

The existing station administration panel and authenticated status/profile responses expose pending count, retained summaries, last durable sequence, last acknowledgement, expiry/compaction/eviction counts, recovery state and storage errors. Reporting diagnostics are station-authorized. Public history shows an unknown start or uncertain clock explicitly. No separate management application was introduced.

## Remaining limits

This is bounded best-effort reporting with durable reconciliation evidence, not a lossless audit of every frame. Before-admission kills, complete journal loss, summary/execution eviction, deleted source references and unobserved terminal events can remain unknown. There is no distributed fencing of a maliciously concurrent pair of independently configured broadcasters: local spool ownership and station transactions cover the authorized single-engine deployment contract. Receipt cleanup is activity-driven; inactive bounded rows remain until later activity/normal cleanup. Full history growth follows the existing history policy. Remote storage, permanent rc.d/pkg integration, scripting and long endurance remain later milestones. No one-hour/six-hour/24-hour/seven-day run was undertaken in M8.
