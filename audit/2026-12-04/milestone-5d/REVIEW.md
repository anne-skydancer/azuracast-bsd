# Milestone 5D — lifecycle and failure recovery

Date: 4 December 2026. **Intermediate native qualification; stop for review before
5E.** FreeBSD remains authoritative and Windows the receiving mirror. The corrected
project directive remains in force. There are no production database, infrastructure,
privilege, package-installation or deployment changes. Supervisor remains temporary.

## Authority and scope

The accepted M4, 5A, 5B and 5C commits and immutable evidence trees are preserved
ancestors. The unchanged standalone M4 harness remains an independent fixture-based
control; full lifecycle qualification uses real PHP application callbacks. The original
M4 release binary remains at its accepted SHA-256
`f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224`.
The 5D candidate is built into an external private Cargo target. Composer and Cargo
locks and the accepted application/control harnesses remain unchanged. The native
pre-existing `tests/Broadcast/.gitignore` line-ending difference is excluded from commits
and synchronization.

The implementation starts at `86eeb884a`; the exact final qualification revision,
per-run source hashes and binary identities are recorded in `summary.json` and the run
artifacts. The final source/harness revision is `ba70559c488042b9eabee1c4e75cba9bbd9a809b`. The final harness revision adds explicit shutdown readiness/publication and
child cleanup assertions, and derives the media restoration budget from the existing
27.517551-second fallback file. A prior 40-second assertion expired while queued fallback
audio was still playing; no engine fallback behavior was changed. The fault run preceding that addition passed all its checks;
its production sources are byte-identical to the final fault and endurance runs.

```text
PHP scheduler → PostgreSQL persisted queue → authenticated PHP-FPM callbacks
 → native Rust engine → existing FFmpeg MP3 + AAC/HLS encoders
 → private Icecast/HLS → four independent decoded listeners
 → durable engine feedback → transactional receipt/history → public now-playing API
```

Two broadcasting stations use independent local media libraries. A third,
non-broadcast station explicitly shares one library and isolates protocol/concurrency
probes. Broadcast queue entries come from actual application scheduling and request
workflows. The transparent callback gateway forwards the real application's responses;
it can reject before execution, delay transport or discard an actual acknowledgement.
It never supplies a successful fixture callback response.

Every run owns a new socket-only PostgreSQL database and non-superuser application
role, loopback ports, Valkey and generated service configurations under the existing
unprivileged cache. No infrastructure PostgreSQL, rc services or host IPC settings
are accessed. Actual source revisions, dependency versions, commands, migrations,
schema drift, application responses and decoded listener samples are retained.

## Reproduced defects and narrow repairs

| Demonstrated defect | Repair and exact source paths |
| --- | --- |
| An absent optional ACME directory prevents plain HTTP configuration. A rejected engine configuration can overwrite the working file. | Handle absent optional ACME assets in `backend/src/Radio/Frontend/Icecast.php`; validate before writing in `backend/src/Radio/AbstractLocalAdapter.php`, `backend/src/Radio/Configuration.php` and `backend/src/Controller/Api/Stations/ServicesController.php`. Verification diagnostics retain both output streams in `backend/src/Radio/Backend/StreamEngine.php`. |
| Supervisor's startup state lags actual audio by roughly nine seconds. A process, responsive control interface and audible online state are conflated. | Distinguish process presence, authenticated control readiness and observed frontend/HLS availability in `backend/src/Radio/AbstractLocalAdapter.php`, `backend/src/Radio/Backend/StreamEngine.php`, `backend/src/Entity/Api/StationServiceStatus.php`, `backend/src/Entity/ApiGenerator/NowPlayingApiGenerator.php` and `backend/src/Nginx/HlsListeners.php`. |
| A lost next-song acknowledgement can consume another queue row; an engine restart strands unplayed prepared rows. The prior retry path incurs about 24.56 seconds of delay. | Stable boot and logical claim IDs in `engine/src/callbacks.rs`; fast bounded transport retries; station-row transactions, unique claim constraint and recovery in `backend/src/Radio/EngineProtocol.php`, `backend/src/Radio/AutoDJ/Annotations.php`, `backend/src/Entity/StationQueue.php`, `backend/src/Radio/Backend/Command/NextSongCommand.php` and `backend/src/Controller/Api/Internal/EngineCallbackAction.php`. |
| A false feedback response is treated as an acknowledgement. Pending feedback is process-local, and receipt retention has no safe bounded contract. | Require HTTP 200 plus JSON `true`; stable versioned identities and fsync-backed bounded outbox in `engine/src/callbacks.rs`, `engine/src/feedback.rs`, `engine/src/feedback_store.rs`, `engine/src/config.rs` and `engine/src/main.rs`. Transactional history/receipt and durable queue occurrence guard in `backend/src/Radio/Backend/Command/FeedbackCommand.php`, `backend/src/Entity/EngineFeedbackReceipt.php`, `backend/src/Entity/SongHistory.php`, `backend/src/Entity/Station.php` and `backend/src/Sync/Task/CleanupHistoryTask.php`. |
| Icecast 2.5.0 hangs during graceful shutdown with connected/admin-observed listeners, including with a 40-second stop timeout. | An unmodified debug build and LLDB show `__listensocket_free` blocked from `fserve_shutdown`. Two read-lock releases in `build/patches/icecast-2.5.0-admin-listener-locks.patch` repair the dependency. `tests/ApplicationLifecycle/build_icecast.py` verifies the official source archive and builds privately. Optional `ICECAST_BINARY` selection in `backend/src/Environment.php` follows the existing binary-path mechanism. |
| HLS media sequence rewinds on an engine restart. | `engine/src/hls.rs` uses existing FFmpeg `append_list`, `discont_start` and `epoch_us` options. Native restart qualification checks increasing sequence and recovered decoded media; the encoder and bitrate remain unchanged. |

Final native fault qualification passes **67 checks**. The unchanged standalone M4
control passes all **16 assertions**; the 5C calendar matrix passes **58 checks** and
its complete workflow/listener control passes. The candidate engine SHA-256 is
`4c0f3d0066cd660845f4f090047305ddcd8fb6c54c494b80a845c53eecb49970`.

The additive PostgreSQL migration is
`backend/src/Entity/PostgresMigration/Version20261204000400.php`. It adds the station
boot/watermark, queue claim/playback identities, receipt queue link, expiry and native
constraints/indexes. Frozen baseline migration 001 and accepted migrations 002/003 are
unchanged. Fresh current-schema installation and the accepted 5A upgrade control preserve
existing users and find no mapping drift. Rollback requires a backup; legacy data migration
remains separate. No transitional MySQL/MariaDB architecture was expanded.

Before-repair artifacts distinguish product reproductions from developmental harness
attempts. Early decoder exits required explicit consumer reconnect logic in the harness;
a test sampling an empty prepared queue and an insufficient delayed-event wait were
harness timing defects, not asserted product defects. The 30-second metrics smoke was
incomplete by design and is not the endurance qualification.

## Feedback receipt retention contract

The sender and receiver enforce a **300-second maximum retry lifetime** from event
admission. This bounds recovery backlog while retaining roughly sixty normal five-second
transition events per station. The 15-minute qualification spans three complete windows.
The contract intentionally requires reconciliation after expiry; it does not promise
unlimited delivery or exactly-once physical playback after a crash.

Each boot has a random 128-bit nonce and start timestamp. Each feedback event fixes its
issue timestamp, nonce and sequence before the first attempt. Authenticated transport
headers overwrite reserved body fields. Future clock skew is limited to 30 seconds.
A dedicated station-temp outbox admits at most 64 records of at most 20 KiB, using
atomic write/fsync/rename/directory-fsync before notification. A replacement boot drains
surviving records before opening a new queue epoch. Only a committed HTTP 200/JSON-true
acknowledgement or explicit retry deadline removes a record. Storage/admission/expiry
failures are logged as requiring reconciliation.

A PostgreSQL station-row transaction commits history, receipt and queue feedback
identity together. Matching retries acknowledge without duplicate history or current-song
rewind. Late unseen events become history without replacing newer current state.
The queue row retains its occurrence identity after receipt pruning. Cleanup advances a
persisted, monotonically increasing station rejection watermark in the same transaction;
expired events cannot recreate state after receipt deletion. Offline stations are also
pruned through the existing cleanup task. Tests advance a disposable station's watermark
to exercise the rollback fence; the host clock is never changed.

Historical unversioned receipts are retained indefinitely. Once a versioned engine owns
a station, unknown legacy events cannot grow that set, while matching historical retries
remain acknowledged. This is a finite compatibility set, not arbitrary unsafe expiry.
Running an old producer indefinitely before upgrading is outside this bounded-growth
contract. Event identities are probabilistically unique through operating-system entropy;
there is no claim of mathematical collision impossibility or tolerance of arbitrary clock
rollback while admitting new boots.

## Reproduction

Run from the authoritative checkout as the existing unprivileged build account.
`tests/ApplicationLifecycle/README.md` contains private-cache setup, pinned Icecast
build, complete fault and 900-second endurance commands. Native checks and accepted
controls use:

```sh
C="$HOME/.cache/azuracast-qualification/application"
E="$C/milestone5d/engine-target/release/azuracast-engine"
I="$C/milestone5d/icecast-source/icecast-2.5.0/src/icecast"
python3.12 tests/ApplicationLifecycle/verify_native.py "$C"
cargo test --manifest-path engine/Cargo.toml --locked --offline \
  --target-dir "$C/milestone5d/engine-target"
cargo build --manifest-path engine/Cargo.toml --release --locked --offline \
  --target-dir "$C/milestone5d/engine-target"
python3.12 tests/ApplicationLifecycle/run_m4_control.py \
  "$HOME/.cache/azuracast-qualification/broadcast" --engine "$E" --icecast "$I"
python3.12 tests/ApplicationLifecycle/run_application_control.py 5b "$C" --engine "$E"
python3.12 tests/ApplicationLifecycle/run_application_control.py 5c "$C" --engine "$E"
```

Keep these controls separate from the endurance measurement. Artifact manifests bind
published files to SHA-256; private service configurations, keys, raw database directories
and dependency binaries are excluded from committed evidence.

## Results and evidence interpretation

Measured final fault recovery observations:

| Observation | Measurement |
| --- | --- |
| Encoder SIGKILL to identifiable listener audio, engine PID unchanged | 7.335 seconds |
| Complete application station restart to two identifiable media tones | 20.125 seconds, including the service call |
| Media directory restoration to two identifiable media tones | 32.633 seconds; 76.035-second bound derived from admitted fallback and normal media |
| Graceful Icecast service stop, station A / B | 0.449 / 1.223 seconds |
| First observed online publication relative to first decoded listener arrival | -0.966 seconds using completed HTTP observations; availability is observed before the external decoder produces its first sample |

These are single controlled observations, not latency percentiles or service-level
guarantees. Arrival records preserve timing across all other injected faults.

See `summary.json`, the fault and endurance `lifecycle-results.json`, native control
logs and `endurance/endurance-summary.json` for counts and measured recovery times.
The final fault run covers startup, configuration rejection/preservation, engine kill,
encoder termination, HLS permission failure/restoration, private PostgreSQL and Valkey
interruption/recovery, lost/failed/delayed callbacks, feedback replay across process death,
persisted queue recovery, concurrent claims/requests, cross-station ownership, missing
media and restoration, full application restart, independent station activity, graceful
Icecast shutdown, offline publication, control readiness and child-process cleanup.

The original M4 assertions run with explicitly selected candidate binaries; the accepted
5B and sequential 5C assertions run with candidate binary selection and transport header
forwarding only. No successful response or assertion is replaced. 5C's accepted shuffle,
random and timezone investigations are preserved; their source conclusions remain valid.
No scheduling selector or encoder implementation is rewritten for 5D.

The bounded workload runs two engines, two Icecast instances and four actual MP3/HLS
listeners for 900 seconds, with normal scheduling and a real request each minute. It
records process/CPU/RSS/thread/FD counts, queue/receipt growth, PostgreSQL counters and
relation sizes, Valkey memory/clients/statistics, audio arrival timestamps/RMS, public
metadata and state observations every few seconds. CPU values are sampled `ps` utilization
and cumulative CPU time; scheduler CLI invocations and listener/qualifier costs are excluded
from the reported persistent service process totals. RSS sums can count shared pages more than once. RSS changes are observations, not
proof of leak-free operation.

Lossless FLAC files contain original captured PCM. `audio-integrity.json` verifies that
independent decoding reproduces its exact hash. Arrival timestamps/sample offsets retain
stalls; no silence is synthesized across outages. Fault listeners explicitly restart after
decoder exit, with timestamps retained. Endurance requires zero decoder restarts and zero
unexpected silent decoded blocks, with separate MP3/HLS delivery-gap bounds. Application
selection, queue claim/cue, engine feedback admission, decoded listener arrival, committed
history and completed public API observations remain distinct. A feedback timestamp is
an engine notification time, not an exact acoustic sample clock. `application-audio-correlation.json` links 5D engine occurrences to station/media,
optional playlist, queue, history, completed callback/publication times and decoded
frequency windows. Raw snapshot `time` is polling start; publication analysis uses
actual HTTP response completion. The retained 5B control contains additional
media/playlist/queue/history/audio correlation.

## Bounded endurance measurements

The final endurance run passes **42 checks**, lasts **900.393 seconds**, and records
**170 resource samples** and **15 real request submissions**. All **1,667** public
now-playing observations match persisted history. Post-run read-only inspection of the
same private databases closes the final sampling boundary: correlation covers **48**
engine occurrences in the fault run and **368** in endurance. Each is linked to its
station/media, optional playlist, queue and persisted history. Decoded pure-tone windows
remain within the correct station library in all four endurance listeners.

| Measurement | Observed result |
| --- | --- |
| MP3 decoded audio during the endurance phase | 900.4 seconds per listener; maximum arrival gaps 0.204 / 0.205 seconds |
| HLS decoded audio arriving during the phase | 904 / 902 seconds; maximum arrival gaps 3.000 / 3.000 seconds |
| Unexpected silent decoded blocks / listener restarts | Zero / zero in all four listeners |
| Broadcasting station receipts after the first window | 60 per station; legacy probe retains one compatibility receipt |
| Unplayed / prepared queue bounds | At most nine / two; normal sampled unplayed depth is six |
| Persistent service processes | 26 throughout sampled endurance |
| Engine descriptor medians, early → late | 14 → 14 for each engine |
| Engine RSS medians, early → late | 36,840 → 47,452 KiB; 40,460 → 50,396 KiB |
| Combined engine cumulative CPU increase | 2.13 CPU-seconds; recorded sampled percentages round below 0.1% |
| Encoder cumulative CPU increase | 28.48 CPU-seconds across four existing FFmpeg encoders |
| Persistent service RSS sum range | 1,180,068–1,241,808 KiB; shared pages can be counted more than once |
| All-service descriptor range | 487–902; PostgreSQL accounts for the transient peak, engines remain bounded |
| Valkey allocated memory, initial → final | 2,333,544 → 19,866,024 bytes |
| Receipt / queue relation sizes, initial → final | 81,920 → 196,608 bytes / 180,224 → 524,288 bytes |
| PostgreSQL deadlocks / temporary files | Zero / zero |

HLS decoding is bursty and can consume previously buffered segments within a wall-clock
window, so decoded duration is not a sample-accurate elapsed-time measurement. Queue and
history totals grow as completed events are persisted; the bounded queue assertion concerns
unplayed work. PostgreSQL relation size includes reusable heap/index allocation, rather
than only live receipt rows. `endurance/component-resources.json` and the complete metrics
retain component CPU/RSS/descriptor values, cache growth and database counters.

Engine and cache memory increased during this short workload. The run establishes no
long-term memory ceiling or absence of leaks. Longer soak qualification must establish
allocator/cache plateaus and expiry behavior before a production readiness claim.

## Remaining limits and review gate

- This is intermediate qualification with short eight-second local signals and two
  stations; final production soak, capacity, long-form media, every codec/DSP mode and
  all live-DJ lifecycle combinations remain unqualified.
- Recovery can include buffered audio, silence or reconnect delay. A station restart
  is disruptive. Consumers may need to reconnect; the harness records those restarts.
  The existing five-second public playback-time adjustment remains.
- PostgreSQL interruption uses controlled private shutdown/restart, not host power loss,
  storage corruption or every database crash mode. Valkey is disposable in-memory cache.
  Arbitrary network partition lengths and disk-full feedback admission require the explicit
  reconciliation contract; guaranteed history delivery after the retry window is not claimed.
- Native HLS freshness has a bounded segment-age observation delay. Epoch/append sequence
  recovery is tested with retained HLS state and normal clock progression; complete output
  state loss combined with a clock rollback remains unqualified.
- Graceful Icecast results require the documented dependency patch. Shipping that repair
  through a production FreeBSD package is outstanding packaging work, with no system package
  changed here. The standalone/application controls preserve their original dependency and
  lifecycle assumptions; their pass does not qualify stock Icecast graceful shutdown.
- Missing storage is an unavailable owned directory or permission failure, not a privileged
  ZFS/nullfs mount operation. Accepted missing-mount/catalog protection remains intact.
  Remote staging and nested-mount recovery remain subsequent storage qualification work.
- Failed media preparation can leave a claim unplayed while the engine plays fallback
  and advances to later selections. Restoring storage does not interrupt admitted fallback
  audio or guarantee replay of every missed selection; a new boot recovers prepared/unplayed
  rows. Catalog/library protection and audible resumption are qualified separately.
- A continuous outage exceeding 300 seconds with a full live engine journal was not an
  end-to-end fault case. Native outbox bounds/expiry tests and actual application receipt
  expiration/replay checks establish those protocol boundaries; longer failure combinations
  remain subsequent qualification.
- Feedback deduplication is transactional at the database occurrence boundary. Playback
  interrupted before durable feedback admission can be replayed after recovery; this is not
  an exactly-once audible playout guarantee. Existing legacy receipts remain a finite retained
  compatibility cost. Supervisor is still temporary and no permanent supervisor is selected.

Stop here for Milestone 5D review. No Milestone 5E implementation, architectural expansion,
production deployment or push is authorized by this report.
