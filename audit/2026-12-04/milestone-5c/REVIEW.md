# Milestone 5C — scheduling, requests and authorization

Date: 4 December 2026. **Native functional qualification completed within the
scope below. Stop for review before Milestone 5D.** This is not a production,
provider-wide storage, exact-time playout or lifecycle readiness claim.

## Authority, source and preserved work

FreeBSD is authoritative; Windows is the receiving mirror. The corrected project
directive remains in force. Application repairs are committed as
`da81d7d89745d4a51f04f8ab821ac8fde3f40504`. Final listener qualification uses
`b9761c231c9f1138597ac9ea2a8d3fe1d3b305ad`, which adds only a harness timestamp
correction: publication observations are timestamped after the actual HTTP response,
rather than before the polling cycle. Per-run source hashes verify every tested
changed application/harness file against that exact revision. The evidence commit
changes documentation and recorded artifacts only.

These accepted commits and their complete evidence remain preserved ancestors:

- M4 broadcast baseline: `2024cbdb76e3384643787cc6a7169e6407883983`.
- 5A PostgreSQL readiness: `21f0b5d9b15745fc21c711a244dade9f5f34c57a`.
- 5B qualified implementation: `7fa44c479142360d8ae073c4745459a07c4df254`.
- 5B evidence/review: `7f10194d435078a83592d84a805c512fb6ccd9ac`.

The Rust tree, release binary, encoders, standalone M4 harness, accepted 5B harness,
Composer lock and accepted audit trees are unchanged. The engine's SHA-256 remains
`f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224`.
The pre-existing unstaged `tests/Broadcast/.gitignore` line-ending difference was
preserved and excluded from commits and synchronization.

No production database/infrastructure was accessed or changed; no root escalation,
package upgrades, deployment changes or pushes occurred. Supervisor remains temporary
integration tooling. No audio-engine redesign, graph runtime, scripting selection
or encoder replacement was undertaken.

## Native path and results

```text
real PHP scheduling/request policy → PostgreSQL queue
 → authenticated PHP-FPM nextsong/cp → preserved Rust engine → existing MP3 encoder
 → private Icecast → independent decoded listener audio
 → authenticated engine feedback → receipt/history commit → public now-playing API
```

Each final run installs the frozen current-schema baseline, preserves an existing
user through additive migrations, validates current mappings and finds no schema
drift. All broadcast queue entries are created by real application queue-building
code. Callback responses are the application's actual emitted responses, with no
fixture replacement. Only station 1 broadcasts; other real station identities isolate
ownership, request-policy and concurrency probes.

`summary.json` identifies all final runs and their counts. Each of sequential,
shuffle and random selection passes **58 calendar/rotation checks and 38 application
workflow checks**, plus the retained 5B callback/ownership/replay probes. Each captures
**74 seconds / 592,000 mono 8 kHz 16-bit decoded samples**. Both the request-only
880 Hz track and the scheduled 990 Hz track are audible in all three modes.
Each mode's `listener-decoded.wav` contains the original captured PCM, not a
resynthesized signal; `audio-integrity.json` verifies its bytes.

Normal rotation contains five eight-second files at 330–770 Hz. Sequential mode
checks their order across cycles while excluding the separately identifiable request
and scheduled tracks. Repository order samples establish membership/permutations for
all modes. Shuffled/random listener results demonstrate actual application selections
and audible passages; they are not a statistical uniformity or exhaustive rotation
proof. Duplicate prevention and existing future queue contents influence selection.

The unchanged 5B control passes its original complete broadcasting assertions and
42-second listener decode. The unchanged standalone M4 control passes **all 16
assertions**. Both controls ran at `da81d7d89`; their backend, engine and control
harness sources are byte-identical at final qualification revision `b9761c231`.
The three final 5C runs used separate private instances concurrently; this is not a
shared-database multi-station load or concurrency benchmark.

Native versions: FreeBSD 15.1-RELEASE-p7 amd64, UID 1001; PostgreSQL 18.7, PHP 8.5.13,
nginx 1.30.8, Valkey 9.1.3, Supervisor 4.3.0, FFmpeg 9.0.2 and Icecast 2.5.0.
Fresh executable version output, exact application/broadcast package identities and
Composer package references are retained. The existing external vendor cache is
bound to the actual checkout by a generated application class map.

Every PostgreSQL instance used a new private data directory, 0700 Unix-socket
directory, configurable port and non-superuser application role, with TCP listening
disabled. Web/cache/Icecast/control listeners used private loopback ports. No system
rc services were started. The runner cleaned up its owned services; final process
verification found none remaining.

## Recorded listener correlations

| Mode | Native run | History / receipts | Audible request ID / queue / history | Audible scheduled playlist / queue / history |
| --- | --- | --- | --- | --- |
| sequential | `workflow-u0dkr57g` | 16 / 16 | 6 / 23 / 11 | 3 / 22 / 10 |
| shuffle | `workflow-eq4_flo5` | 16 / 16 | 6 / 23 / 11 | 3 / 22 / 10 |
| random | `workflow-jmtwdmaj` | 16 / 16 | 6 / 23 / 11 | 3 / 22 / 10 |

## Scheduling, requests and authorization evidence

| Area | Qualified behavior and evidence |
| --- | --- |
| Calendar boundaries | Actual persisted PHP schedule entities at supplied instants cover before/start/inclusive end/after-end, daily and overnight dates/weekdays. `matrix-results.json`. This preserves existing inclusive endpoint semantics. |
| Timezones and DST | Europe/Dublin spring gap and both autumn repeated-hour instants; elapsed spanning windows of one/three hours; Asia/Kolkata hourly rotation at the station-local minute. Host time was not changed. |
| Rotation/eligibility | Hourly window and replay cooldown, once-per-X-songs against application-built queues, minute thresholds, disabled/empty/advanced playlists, single-track and loop-once scheduling. Rejected playlist selections leave no new queue row or playlist playback timestamp. |
| Live scheduled playout | A real single-track playlist prioritized over requests is selected for the next UTC minute window. Its distinct 990 Hz audio, queue/playlist/media/history IDs, authenticated callbacks and public publication are correlated. Synthetic matrix tests establish the end boundary; these listener captures do not establish hard cuts or forced interruption at that end. |
| Public requests | Real anonymous HTTP submission, duplicate admission prevention, direct-ID schedule validation, immediate catalog refresh after schedule changes, cross-station IP cooldown denial and admission after expiry. `workflow-results.json`, `http-events.jsonl`. |
| Delay/priority/recent tracks | Normal delayed request versus the real operator `files/batch do=queue` skip-delay path; lower/upper delay checks; playlist-over-request precedence; repository recent-track exclusion after actual feedback. These policy probes do not claim every priority/admin batch concurrency case. |
| Requested audio | An actual anonymous request admits request-only 880 Hz after cooldown. Queue claim, actual decoded passage, request-linked persisted history, receipt and public `is_request` publication are retained. This track is excluded from normal rotation. |
| DJ restrictions | Real authenticated engine auth callback accepts an active correctly scheduled DJ; rejects future-only, inactive, wrong-password and foreign-station DJ credentials. No audible live DJ application session is claimed. |
| Real middleware | Anonymous/admin/operator identities exercise actual application middleware: own-station access succeeds; foreign station/global storage access and foreign playlist IDs are rejected. A foreign playlist ID inside an otherwise authorized local media-edit body is rejected before media or membership writes. |
| Concurrency/repeated callbacks | Native PostgreSQL gates overlap actual HTTP request workers, actual queue builders and late engine feedback replays. One public request row and one request-linked queue row result; distinct queue claims remain preserved. Replayed acknowledgements do not append history/receipts or rewind current/public state. |
| Invalid ownership identifiers | Foreign media, queue, playlist and request IDs, mismatched queue/media identifiers, missing callback key/event identity and unbound request IDs are rejected. Independent negative cases preserve history/receipt counts and relevant membership state. |

## Existing storage mechanisms and qualification bounds

The integrated jail filesystem remains the required default. No external pool or
ZFS privilege is required; optional backing storage is not a new architectural
prerequisite. The following existing mechanisms remain in use:

- `backend/src/Entity/Station.php` binds media, recordings and podcast storage locations;
  `backend/src/Entity/StationMedia.php` binds media to its storage location.
- `backend/src/Entity/StorageLocation.php` and
  `backend/src/Entity/Repository/StorageLocationRepository.php` retain the location
  model and adapter construction.
- `backend/src/Entity/Enums/StorageLocationAdapters.php` retains Local, S3, SFTP and
  Dropbox classes under `backend/src/Entity/StorageLocationAdapter/`.
- `backend/src/Flysystem/StationFilesystems.php` resolves the station's configured
  location into `LocalFilesystem` or `RemoteFilesystem`; remote files are materialized
  in the station's temporary directory by `RemoteFilesystem::getLocalPath()`.
- `backend/src/Controller/Api/Admin/StorageLocationsController.php` provides the
  existing global administration workflow. Actual admin HTTP requests create a local
  location and change an existing library's path to a private configurable directory.
- `backend/src/Radio/Backend/Command/CopyCommand.php` resolves the configured location
  through `StationFilesystems` and reports `isTemp` appropriately. Actual local/shared
  callbacks return the configured real path; traversal is rejected.

Independent libraries have distinct storage IDs/roots and reject foreign media.
Explicitly shared stations resolve one storage ID/root, including after the admin
path change. A shared file becomes requestable only after membership in that
station's own enabled/requestable playlist, within its current schedule. Sharing
storage does not grant another station's playlist, queue or request ownership.

The main listener uses an independent local library. Shared/configured-location
behavior is qualified through actual administration, filesystem resolution, copy
callbacks, requests and ownership checks, not a second shared-library engine
broadcast. S3/SFTP/Dropbox classes are present; live provider credentials, remote
transfer/caching/outages and mount-loss behavior were not qualified. Missing-mount
protection remains an existing gap. No new storage hierarchy or database architecture
was introduced to bypass these mechanisms.

## Demonstrated defects and narrowly scoped repairs

`before-repair/` retains native source hashes, environment and actual observations.
The `accepted5b` reproduction used accepted 5B application code unchanged. Later
reproductions have their individual partially repaired source hashes; none is
presented as a pristine accepted-baseline run or passing final qualification.

| Exact source path | Demonstrated defect and repair |
| --- | --- |
| `backend/src/Controller/Api/Stations/Requests/ListAction.php` | PostgreSQL request listing compared a boolean to integer 1 (500). Use `true`. A cached eligible-playlist list hid actual schedule changes; evaluate current eligibility each time. |
| `backend/src/Controller/Api/Stations/Requests/SubmitAction.php` | Concurrent anonymous requests both succeeded and created duplicate pending rows. Native transaction locks serialize station admission; a transaction-scoped PostgreSQL advisory lock covers the existing cross-station anonymous-IP cooldown. Recheck eligibility inside the transaction. |
| `backend/src/Exception/Http/CannotCompleteActionException.php` | Request validation failures surfaced as 500. The request-specific factory returns 400. Cooldown text retains fractional minutes. |
| `backend/src/Entity/Repository/StationRequestRepository.php` | Shared-storage media inherited another station's request eligibility; future-only direct IDs bypassed schedules; pending lookup used zero rather than PostgreSQL NULL. Require current station storage and current enabled/requestable station-local playlist/schedule at admission and consumption, and use NULL pending semantics. |
| `backend/src/Radio/AutoDJ/Queue.php` | Two concurrent builders consumed the same request into separate queue rows. Serialize queue building with a native station-row transaction. Native predictions now use the preserved engine's minimum three-second transition window; other backend timing is retained. |
| `backend/src/Radio/AutoDJ/QueueBuilder.php` | Rejected request/playlist selections still persisted queue entries or playback markers. Defer those mutations until acceptance. Bulk playlist resets left stale ORM cursor state, repeating the first track in sequential cycles; refresh cursor state before marking accepted selection. |
| `backend/src/Radio/AutoDJ/Scheduler.php` | An hourly test used UTC minutes rather than station-local minutes for a half-hour timezone. Normalize to the station timezone before the hourly rule. |
| `backend/src/Entity/Repository/StationQueueRepository.php` | Actual audio skipped overdue uncued tracks because earlier feedback marked them played. Restrict older-row cleanup to rows actually sent to AutoDJ. Loop-once's aggregate inherited an invalid PostgreSQL ORDER BY; remove ordering for the count query. Existing 5B transactional claims are retained. |
| `backend/src/Entity/Repository/StationPlaylistMediaRepository.php` and `backend/src/Controller/Api/Stations/FilesController.php` | A station-scoped operator could assign local media to a foreign playlist through an edit body. Validate all playlist ownership before any media write or membership mutation; retain repository storage/ownership guards. |
| `backend/src/Radio/Backend/Command/FeedbackCommand.php` | Validate request ownership and queue/request consistency; reject request identifiers without a matching queue. Preserve durable 5B acknowledgement and ownership protections. |
| `backend/src/Entity/StationRequest.php`, `backend/src/Entity/StationQueue.php`, `backend/src/Entity/PostgresMigration/Version20261204000300.php` | Add a partial unique index for pending station/track requests and a unique request-to-queue index. Migration aborts on existing duplicates and demands explicit reconciliation; it deletes no data. Frozen 5A baseline and receipt migration remain intact. |
| `backend/src/Radio/Backend/StreamEngine.php` | Expose the preserved minimum transition window to native application prediction. No Rust/encoder behavior change. Formatting and removal of a redundant nullsafe access also satisfy changed-file static checks. |

No historical MySQL migration translation, transitional database expansion or
legacy data migration was attempted. PostgreSQL remains the sole production backend.
Native syntax, Python parse, changed-backend PHPCS and PHPStan level 6 pass; PHPStan
uses the repository's existing type baseline and the real gettext definitions.

## Timing, evidence interpretation and carried limitations

Selection predicts a future cue/play time. Claim and media-copy success establish
preparation, not audible playback. `StationRequest.played_at` records the accepted
expected scheduling time; it is not an acknowledgement that listeners heard the
track. Actual queue feedback time, history creation, HTTP acknowledgement, public
API observation and decoded windows are separate fields in `correlation.json`.
Initial forecasts can become overdue while the pre-broadcast probes run; live queue
building rebases them. Native feedback no longer discards uncued tracks as a side
effect of that delay.

The public API's existing `played_at` includes the five-second
`SongHistory::PLAYBACK_DELAY_SECONDS` adjustment in
`backend/src/Entity/ApiGenerator/SongHistoryApiGenerator.php`; it is not a raw engine
start timestamp. Publication timestamps describe completed actual API observations,
not the instant a cache write occurred. Listener offsets are not calibrated
wall-clock onset or latency measurements.

The preserved engine overlaps eight-second files, yielding about five-second
feedback/history intervals even for `crossfade_type=none`. Planning now accounts for
that native transition floor; this does not establish hard-cut parity, calibrated
boundary accuracy, all-duration/codec timing or scheduling under interruptions.
Half-second classification requires over 95% of the seven candidate-bin power;
mixtures are retained, and the final half-second of the full 74-second WAV is outside
the classification loop. This is identification, not a general fidelity metric.

Startup online publication still lags audible output through Supervisor's generated
10-second STARTING interval. One unchanged 5B control attempt received an nginx 502
before the PHP-FPM socket existed; its helper attempted to parse HTML as JSON and
failed. The retained nginx logs demonstrate this startup race. An unchanged retry
passed. This is explicit evidence of a harness/startup limitation, not a hidden
passing attempt or a qualified startup-reliability claim.

Private Icecast still required forced cleanup after Supervisor's stop timeout.
Restart/claim recovery, packet loss at handoff, positive live-DJ audio, fresh jail
boot, engine PID/counter event identity across restarts, receipt retention, graceful
Icecast shutdown, provider outage recovery and production operations remain open.
Receipts have no automatic expiry. The isolated overlapping workers establish the
specified correctness cases, not exhaustive deadlock/load or every administration
endpoint qualification. Optional geolocation data is absent; the existing caught
lookup warning does not prevent broadcast but listener analytics are unqualified.

## Reproduction and review gate

Run the commands in `tests/ApplicationWorkflows/README.md` from the exact qualified
FreeBSD revision with the existing external private caches. `--diagnostics-only`
runs middleware/policy probes without audio. Preserve source hashes and raw evidence
with every run. Do not copy fixture credentials or database directories into evidence.
The recorded versions, per-mode native logs, control logs, callback/state snapshots,
WAVs, integrity manifests and before-repair observations support this review.

Synchronization is restricted to committed 5C paths, previewed before application,
and followed by SHA-256 byte verification. The mirror verification record accompanies
the final report. No old accepted evidence is overwritten.

**Stop at the Milestone 5C review gate. Milestone 5D has not begun.** The remaining
lifecycle work does not justify a wholesale audio-engine rewrite or a permanent
Supervisor architecture decision.
