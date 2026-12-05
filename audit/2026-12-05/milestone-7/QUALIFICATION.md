# M7 native qualification and source map

Implementation `53af18048c447db50124703e705c3b726d659533`; authoritative checkout `/repos/azuracast-bsd`. Test working trees descend from accepted M6 `a46da64c1839a2d7bdaacfeffc47aeb6b89cd48c`. Individual `environment.json`, `source-hashes.json`, working-source patches and `binary.json` files distinguish intermediate candidates. `native/qualified-source-hashes.json` maps qualified production/test bytes to the committed implementation. The harness-only pacing follow-up is `08179323f4e8675ce938e1509c923300f0e27a1b`; its final run records hashes of all changed backend/engine files, the M7 harness and the affected frontend files.

## Source references

| Responsibility | Exact source |
| --- | --- |
| Pipeline normalization / retained resampler | `engine/src/decode.rs::StreamResampler` (unchanged); `engine/src/prepare.rs::prepare_track`, `PreparedTrack` |
| Cumulative frames, occurrences and source/output mapping | `engine/src/timeline.rs::{frame_duration,Snapshot::commit,PlaybackEvent,Position,Region}` |
| Emission, interruption, cue handoff and pacing | `engine/src/pipeline.rs::{advance_from_autodj,advance_from_live,emit_transition,OutputSink,StreamClock,pacing_sleep_duration,handoff_frame}` |
| Transition shape/support and live envelope | `engine/src/crossfade.rs::{transition,transition_at,continue_live_fade}` |
| Authenticated timeline endpoint | `engine/src/server.rs`; `engine/src/control.rs::ControlSignals` |
| Lifecycle feedback and replay order | `engine/src/callbacks.rs::FeedbackPayload`; `engine/src/feedback.rs::{send_playback,finish}`; `engine/src/feedback_store.rs::FeedbackStore::load` |
| Bounded native shutdown | `engine/src/main.rs::run` |
| PostgreSQL occurrence identity | `backend/src/Entity/SongHistory.php`; `backend/src/Entity/PostgresMigration/Version20261205000200.php` |
| Transactional phase acknowledgement | `backend/src/Radio/Backend/Command/FeedbackCommand.php::__invoke`; `backend/src/Entity/Repository/SongHistoryRepository.php::changeCurrentSong` |
| Native engine adapter / expected automatic overlap | `backend/src/Radio/Backend/StreamEngine.php::{getPlayback,getTransitionWindowSeconds}` |
| Visible committed occurrence selection | `backend/src/Entity/ApiGenerator/NowPlayingApiGenerator.php::applyEnginePlayback`; `backend/src/Controller/Api/NowPlayingAction.php` |
| Native sampled presentation / legacy offset isolation | `backend/src/Entity/ApiGenerator/SongHistoryApiGenerator.php`; `backend/src/Entity/Api/NowPlaying/{SongHistory,CurrentSong,NowPlaying}.php` |
| Browser and generated interface additions | `frontend/functions/useNowPlaying.ts`; `frontend/entities/ApiInterfaces.ts` |
| Configured readiness path | `backend/src/Environment.php::getUploadsDirectory` |
| Mathematical/offline and actual listener tests | `tests/AudioTiming/{offline,run,checks,analyze,lifecycle_control,regressions}.py`; `tests/AudioTiming/setup.php` |

## Native environment

FreeBSD 15.1-RELEASE-p7 amd64; unprivileged build account. Existing private M6 profile: PHP 8.5.13, PostgreSQL 18.7, Valkey 9.1.3, nginx 1.30.8, corrected Python 3.12.16_1 and Supervisor 4.3.0. Qualified FFmpeg 9.0.2 and patched Icecast 2.5.0 are retained. zstd 1.6.0 and the M6 source-backported Python fixes are unchanged. No system packages were installed.

Exact command output is in `dependency-versions.txt`; all key binaries are in `binary-hashes.json`. `audio-library-versions.json` records actual locked Rust library versions. Composer, Cargo and npm manifests/locks remain unchanged. The frontend check fetched/extracted Node 24.22.3 and npm 12.0.2_1 plus dependencies into a private M7 cache and ran locked `npm ci --ignore-scripts` and `vue-tsc --noEmit`. It is test tooling, not a changed production dependency profile. Package digests and the exact preparation script are retained in `native/` and `reproduce/`.

Final M7 engine SHA-256:

`84cb74f0641028efab8840607ffd2030a2557fb60c719d49ad2523b49e94efa6`

The 67-control 5D rerun used earlier M7 binary:

`0b7b5abb800b479b17e2f2b1f87350bec7493938ba9481e2074a831bfb0ab11d`

It is deliberately not relabeled as the final binary. Later changes reserve tails only in enabled short-media transitions, align sampled public presentation and honor an explicit uploads override. Final affected-path tests and final-candidate M4/readiness are recorded separately.

## Reproduction

Run natively, unprivileged, from the checkout. The profile owns separate data directories, Unix sockets and configurable private ports. Do not select infrastructure services or a deployment environment file.

```sh
C="$HOME/.cache/azuracast-qualification/application"
M="$C/milestone7"
E="$M/engine-target/release/azuracast-engine"
P="$C/milestone6/profile"
V="$C/milestone5e/vendor/autoload.php"
I="$C/milestone5d/icecast-source/icecast-2.5.0/src/icecast"
B="$C/milestone6/broadcast-profile"

CARGO_TARGET_DIR="$M/engine-target" cargo test --locked --manifest-path engine/Cargo.toml
PATH="$B/bin:$PATH" CARGO_TARGET_DIR="$M/engine-target" cargo test --locked --manifest-path engine/Cargo.toml -- --ignored
CARGO_TARGET_DIR="$M/engine-target" cargo build --release --locked --manifest-path engine/Cargo.toml
python3.12 tests/AudioTiming/offline.py "$E" "$M/offline-replay"

python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode none
python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode normal --fade 0.5
python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode smart --fade 0.5
python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode normal --fade 0.5 --variant cue
python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode none --variant repeat
python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode none --variant skip
python3.12 tests/AudioTiming/run.py "$P" --engine "$E" --icecast "$I" --vendor "$V" --mode normal --fade 0.1 --variant short

python3.12 tests/AudioTiming/regressions.py m4
python3.12 tests/AudioTiming/regressions.py baseline-m4
python3.12 tests/AudioTiming/regressions.py 5b --timeline-contract
python3.12 tests/AudioTiming/regressions.py 5c --order sequential --timeline-contract
python3.12 tests/AudioTiming/regressions.py 5c --order shuffle --timeline-contract
python3.12 tests/AudioTiming/regressions.py 5c --order random --timeline-contract
python3.12 tests/AudioTiming/regressions.py 5b --legacy-engine
python3.12 tests/AudioTiming/regressions.py 5c --order sequential --legacy-engine
python3.12 tests/AudioTiming/regressions.py 5c --order shuffle --legacy-engine
python3.12 tests/AudioTiming/regressions.py 5c --order random --legacy-engine
python3.12 tests/AudioTiming/regressions.py 5d
python3.12 tests/AudioTiming/regressions.py readiness
"$P/bin/php" tests/Storage/run.php "$C/milestone5e/storage-deps/autoload.json"
python3.12 tests/Consolidated/run_codeception.py "$P" --engine "$E" --vendor "$V" --suite unit
```

The M7 driver supplies private binary selection, the corrected dependency prefix and the existing engine-instance/claim headers. Original accepted test files remain unchanged. `--timeline-contract` explicitly ports the historical single-callback counting assumption; it requires callback/receipt bijection, one started event/history occurrence and ordered finite completion before running the retained audio/request/publication assertions. Running without this option on M7 intentionally retains the historical count failure, which is archived.

`reproduce/static.py` runs changed-file PHP syntax/PHPCS/PHPStan using the retained native Composer vendor cache. `reproduce/frontend.py` performs the private native frontend type check. These are preparation/qualification scripts, not installers or deployment commands. The source-delta selector in the historical static script uses M6 as its base so it also finds committed M7 changes.

## Measured media and boundaries

| Tone | Original rate/channels | Main fixture source frames | Expected normalized frames | Short fixture normalized frames |
| --- | --- | ---: | ---: | ---: |
| 330 Hz | 48,000 / mono | 204,017 | 187,441 | 33,091 |
| 440 Hz | 32,000 / stereo | 137,031 | 188,846 | 34,496 |
| 550 Hz | 44,100 / mono | 187,426 | 187,426 | 33,076 |
| 660 Hz | 96,000 / stereo | 408,337 | 187,580 | 33,230 |

Cue runs trim [11,025, 165,375), yielding 154,350 frames. start_next at source 2.75 seconds is rebased to cue-relative 110,250 frames; onset spacing is 2.5 seconds and overlap 44,100 frames. Ordinary normal fade 0.5 has 22,050-frame overlap. Disabled and these Smart fixtures' hard-sequential branch have zero overlap. Short normal fade 0.1 retains consecutive 4,410-frame overlaps rather than alternating with zero.

Exact source start/end frames, media/playlist/history/occurrence identifiers and decoded relative intervals are in each `audio/*/audio-correlation.json`. Actual queue and feedback identifiers are in sanitized HTTP/gateway records and snapshots. Each archived f32 stream is stereo 44.1 kHz; `audio-integrity.json` records frame count and both original/archived digests, with decompression equality checked. The archive is lossless with respect to the captured decoded PCM, not a claim that MP3/AAC encoding is lossless.

The listener classifier uses 4,410-frame (100 ms) windows. It checks ordered dominant tones and relative transition intervals within 160 ms. It does not equate dominance crossover to the first nonzero mixed contribution. Offline exact coefficients/frame counts and engine regions establish that support boundary separately.

Pacing uses output-frame delta against monotonic observation delta. Earlier runs recorded end-of-loop observations containing application work and use a 350 ms observation allowance; the final bracketed measurement samples around the engine HTTP request, separating that work from pacing. Its allowance is the 100 ms emission quantum, request brackets and 20 ms execution allowance. Inspect the result's observation description rather than interpreting either difference as a long-duration drift rate.

## Preservation and scope

`source-preservation.json` verifies accepted ancestors, unchanged accepted source/evidence trees, unchanged manifests/locks and the hashes of all preserved M4/M5D/M5E and M6 dependency binaries. The existing native CRLF-only difference at `tests/Broadcast/.gitignore` remains unstaged and excluded from synchronization.

Full frontend bundling/offline generic-asset readiness is not certified: the private source checkout has no built Vite manifest. The actual timing path begins publishing media after the first real committed occurrence, while the scheduler runs throughout application startup. No queue row or callback response is manually substituted. Installation/asset packaging remains an explicit later gate.

No long-duration endurance was performed. `artifact-sha256.json` covers the published evidence files. Synchronization is a receiving-mirror operation only: preview the committed delta, receive the authoritative branch, then compare every changed file's SHA-256 and Git revision before declaring the mirror complete.

Final bracketed short run: audio delta 19.685442177 s; monotonic delta 19.633870231 s; endpoint difference 0.051571946 s; allowance 0.120287305 s. No long-duration drift rate is inferred.
