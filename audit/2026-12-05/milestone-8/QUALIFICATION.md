# M8 native qualification

FreeBSD `/repos/azuracast-bsd` is authoritative. All application runs used fresh, disposable, socket-only PostgreSQL clusters and private HTTP/cache/Supervisor/Icecast processes owned by the unprivileged build account. No production service, database, package or infrastructure was changed. Accepted M1–M7 evidence, source controls and release binaries were preserved.

## Reproduce

From the authoritative checkout, with the existing private dependencies:

```sh
C="$HOME/.cache/azuracast-qualification/application"
M="$C/milestone8"
P="$C/milestone6/profile"
E="$M/engine-target/release/azuracast-engine"
I="$C/milestone5d/icecast-source/icecast-2.5.0/src/icecast"
V="$C/milestone5e/vendor/autoload.php"
B="$C/milestone6/broadcast-profile"

CARGO_TARGET_DIR="$M/engine-target" cargo test --locked --manifest-path engine/Cargo.toml
PATH="$B/bin:$PATH" CARGO_TARGET_DIR="$M/engine-target" cargo test --locked --manifest-path engine/Cargo.toml -- --ignored
CARGO_TARGET_DIR="$M/engine-target" cargo build --locked --release --manifest-path engine/Cargo.toml
python3.12 tests/AudioTiming/offline.py "$E" "$M/offline-replay"

python3.12 tests/DurableFeedback/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --checks protocol
python3.12 tests/DurableFeedback/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --checks recovery
python3.12 tests/DurableFeedback/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V"
python3.12 tests/DurableFeedback/timing.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode normal --fade .5
python3.12 tests/DurableFeedback/timing.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode normal --fade .1 --variant short

python3.12 tests/DurableFeedback/regressions.py 5b --timeline-contract
python3.12 tests/DurableFeedback/regressions.py 5c --timeline-contract --order sequential
python3.12 tests/DurableFeedback/regressions.py 5c --timeline-contract --order shuffle
python3.12 tests/DurableFeedback/regressions.py 5c --timeline-contract --order random
python3.12 tests/DurableFeedback/regressions.py 5d
python3.12 tests/DurableFeedback/regressions.py baseline-m4
python3.12 tests/DurableFeedback/regressions.py m4
python3.12 tests/DurableFeedback/regressions.py readiness
"$P/bin/php" tests/Storage/run.php "$C/milestone5e/storage-deps/autoload.json"
python3.12 tests/Consolidated/run_codeception.py "$P" --engine "$E" --vendor "$V" --suite unit
```

`reproduce/static.py` performs changed-file PHP syntax, PHPCS and PHPStan level 6 checks against the retained private vendor cache. PHPCS has zero errors and line-length warnings, separately retained; PHPStan and syntax checks pass. `reproduce/frontend.py` performs native Vue/TypeScript checking. No Composer/Cargo/npm lockfile or dependency declaration changed. Dependency versions, hashes and accepted-binary preservation are recorded separately.

## Evidence interpretation

The protocol suite uses deliberately constructed events through actual authenticated PHP middleware and PostgreSQL. It proves persistence, ordering, ownership and transaction behaviour; it is **not acoustic evidence**. It covers concurrent duplicate delivery, conflicting payload rejection, completion before commencement, late commencement, completed-phase fencing, metadata after interruption, explicit resume, same-millisecond distinct occurrences, foreign station/media identifiers, stale position checkpoints, unknown tails, an observation older than 300 seconds, a fresh recovery carrier, forced transaction rollback, receipt expiration, 4,200 inserted fixture receipts against the 4,096 production cap, causal retirement, clock rollback with previous-execution proof and M7 import.

The real broadcasting suites use the real PHP scheduler, queue claims, media-copy callbacks, engine and application feedback. They do not substitute selection/callback responses or inject broadcast queue rows. The gateway deliberately fails or delays transport; successful responses come from the actual application.

The recovery suite records four decoded listeners (two independent stations, MP3 and AAC HLS), real DJ authorization/live audio, dropped and delayed acknowledgements, a kill after the actual database commit while its response is withheld, an ordinary-playback kill with pending durable feedback, a crossfade kill, PHP worker-group restart, private PostgreSQL interruption/restart, journal permission failure/restoration and independent-station continuity. It distinguishes replayed identity, committed receipt, old unknown final positions and new engine execution. It does not assert uninterrupted sound through deliberate engine termination; it measures recovery instead.

The 30-second outage suite uses 0.75-second sequential local sources and a 0.1-second normal fade on station A; station B uses independent eight-second sources. It fills the 64-record outbox, demonstrates compact summary recovery, responsive skip and continuous actual decoded MP3/HLS output on both stations. RMS windows are acoustic sample evidence. Wall-clock decoder arrivals establish observations during the outage; decoded HLS sample duration is **not** treated as wall-clock acoustic latency.

`controls/final-*` identifies the final native implementation/binary tests. `timing-sweep` retains all seven M7 variants and their actual candidate hashes: gapless, normal .5, Smart .5, cue, repeated media, skip and .1-second short transitions. Some sweep runs preceded the final compact checkpoint representation; they are not relabelled as executions against the final binary. The final normal/short repeats, M8 recovery/outage runs and M5D control cover the final representation. No DSP, decoder, resampler, timeline, encoder or transition implementation changed in M8.

Every run records its actual HEAD plus working-source hashes, because implementation was qualified before its commit. `REVIEW.md` binds those results to the committed implementation. Exact per-control binary hashes and source evidence take precedence over a filename containing “final”. Accepted M7 evidence remains valid in its original scope; earlier M7 M5D qualification is not retroactively called a final-M7 run.

## Versioned control adaptations

Original accepted tests remain unchanged. `tests/DurableFeedback/regressions.py` loads an explicit M8 view:

- Source lifecycle assertions still require unique callback/receipt identities, one commencement/history occurrence, ordered frames and finite terminal endpoints. Delivery-only reconciliation carriers and diagnostic filler/live events are distinguished from song starts; their receipts are still accounted for.
- After a stopped engine, public current playback must be null and last-confirmed history stable across late replay. The obsolete fixture assumption that an offline engine retains an active public song is replaced with those stronger M8 assertions. Running-publication and decoded request/scheduling assertions remain.
- The journal snapshot's pending list replaces the old one-JSON-file-per-event fixture inspection. Receipt removal and replay assertions remain.
- The lost-nextsong-ack fault also requests a real skip to trigger the handoff within the retained 20-second observation window, rather than waiting through two already admitted 27.5-second fallback files. Its claim-identity and duplicate-consumption assertions remain.
- The accepted private dependency prefix is selected explicitly. The final M8 drivers also correct inherited runner PATH selection so engine-spawned encoders use the corrected M6 private broadcast profile, rather than just correcting the listener's decoder. Earlier candidate runs using the inherited encoder prefix are retained only in their documented scope. FFmpeg remains 9.0.2; packaging/service changes are outside M8.

The initial M8 wrapper accidentally selected the preserved M7 binary for early regression controls; those remain legacy controls, not M8 qualification. The corrected driver and per-run hashes identify the actual M8 executions. Fixture failures included reading a snapshot as an individual payload, dereferencing null offline now-playing, a DJ mount differing from the configured mount and FFmpeg refusing a root-only Icecast URL. The live fixture now explicitly configures `/live`. A first timing invocation used a 2.5-second fade with an analyzer written for the accepted .5-second fixture; its dominant-tone assumption failed in the long overlap. The accepted commands/assertions were restored, with no audio-engine change to accommodate that fixture.

## Demonstrated repairs

`investigation` retains native failures and targeted reruns:

1. A delayed interrupted event overwrote an already completed M7 occurrence. Causal phase fencing repairs the compatible legacy path and v2 merge.
2. The first saturated-outbox run kept audio continuous but failed recovery because an older checkpoint was compared against a newer completed event. The sender excludes stale checkpoints; the receiver validates their domain and only advances confirmed positions. The original recovery assertion was retained.
3. Missing retained queue/media references caused perpetual recovery retries. The application now commits an explicit unavailable-evidence disposition after checking surviving ownership, without creating invented history.
4. Metadata incorrectly reopened interrupted audio. Only explicit emitted resume now reopens it; completed playback stays terminal.
5. Importing an accepted M7 occurrence discarded its known commencement timestamp. Legacy confirmed timestamps are preserved without inventing unretained start output frames.
6. Position checkpoints redundantly copied source metadata, consuming the persistent size budget. A failing native bound test led to compact emitted-position-only checkpoints. Expiry sequence envelopes are also attributed to their original execution across restart, with deterministic native coverage.

Pure native tests also cover 300-second logical expiration, 64-record/512-summary exhaustion, bounded eviction markers, exclusive spool ownership, nonblocking admission while the owner is paused, invalid/oversized persistence, failed atomic replacement and restoration. Logical advancement is labelled as such; no 300-second production retry default was reduced for qualification.

## Limits

The contract explicitly retains unknown pre-admission tails, unobserved terminal positions, bounded eviction and unrecoverable-reference outcomes. This is not a production soak or proof of arbitrary concurrent capacity. No hour/six-hour/day/seven-day endurance run was performed. Representative release-candidate workloads, resource plateau assessment, native service/packaging completion, storage expansion and final deployment/security qualification remain later work. Lua integration and M9 were not started.

The bounded resource observation originally used a malformed ps column label: RSS is retained, but CPU percentage is unavailable for that sample. The test-only column format was corrected and validated with a native probe; no CPU plateau claim is made.
