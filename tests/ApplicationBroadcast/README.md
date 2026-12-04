# Milestone 5B — native application broadcasting slice

This harness runs the real PHP scheduler, PostgreSQL queue, authenticated PHP-FPM
callbacks, accepted Rust engine, FFmpeg MP3 encoder, private Icecast listener,
feedback/history handling and public now-playing API. It substitutes no callback
responses and inserts no queue entries. The standalone `tests/Broadcast` harness
remains an independent fixture-based engine regression control.

## Reproduction

Use the authoritative FreeBSD checkout as the unprivileged build account. Reuse
the private 5A application tools/vendor cache and M4 broadcast tools/release binary:

```sh
python3.12 tests/ApplicationBroadcast/run.py \
  "$HOME/.cache/azuracast-qualification/application" \
  --vendor "$HOME/.cache/azuracast-qualification/native/vendor/autoload.php"
python3.12 tests/Broadcast/qualify.py \
  "$HOME/.cache/azuracast-qualification/broadcast"
```

Application package provisioning is documented in `tests/Application/README.md`;
broadcast package provisioning is in `tests/Broadcast/provision_native.py`.
No system package installation, root access, infrastructure database connection or
rc service calls are used. Existing jail IPC prerequisites from 5A still apply.
The runner refuses a deployment `azuracast.env`, discards inherited database
settings, owns its private PostgreSQL socket/data directory and high port, and
uses a non-superuser application role. `--port` and `--vendor` are configurable.
The generated application class map binds the reused vendor autoloader to the
checkout being tested, including when reproducing an earlier source revision.

The runner records the source revision, status, changed-source hashes and accepted
engine binary identity. Run artifacts are under the external application cache's
`broadcast-runs`; `latest-broadcast-run.txt` identifies the latest attempt. Do not
publish `fixture-private.json`, raw credentials or full database directories.

## Data, processes and observations

`setup.php` installs the frozen 5A baseline, persists a real user, applies the
additive feedback-receipt migration, and verifies the user survives. It validates
all current mappings and checks for schema drift. It imports six generated,
eight-second PCM WAV files using the real media metadata repository, assigns a
single sequential playlist, and invokes the real `BuildQueueTask`/scheduler.
The main station has six distinct tones: 330, 440, 550, 660, 770 and 880 Hz.
There are no manually constructed or inserted `StationQueue` rows.

Only one station broadcasts. Separate non-broadcasting fixture identities allow
ownership and concurrency tests without consuming the broadcast station's queue.
One identity explicitly shares another station's media storage to verify that
legitimate storage sharing remains supported.

PHP-FPM/nginx, Icecast and the station's application-generated engine command run
under private temporary Supervisor. Valkey and PostgreSQL are owned private
processes. Short Unix-socket paths avoid the native socket path limit. Engine
start/stop uses the actual PHP backend adapter and Supervisor client; the private
generated engine program disables autostart only to let pre-broadcast probes finish.
`tick.php` invokes the real queue and now-playing tasks periodically, without
fabricating their output. Full station lifecycle/boot qualification remains later.

The HTTP entry point records request/response timing, IDs, payloads and statuses,
then emits the real application's response. It neither replaces responses nor
implements a callback server. Credentials are excluded from observation records.
Scheduler/database snapshots, callback records, receipt/history joins and public
API snapshots distinguish selection, claim, cueing, feedback commit/acknowledgement
and now-playing publication. The listener independently fetches Icecast and decodes
42 seconds of real MP3 into mono 8 kHz PCM. Half-second spectral measurements
identify the source tones, including mixed transition windows. This identifies
media/queue/history order; it is not a general audio-fidelity or latency benchmark.

## Targeted correctness checks

- A PostgreSQL row lock gates two real PHP-FPM workers. Before repair, both claimed
  the same queue row; after repair, they wait at queue selection and claim distinct
  rows. PostgreSQL transactions hold the queue row lock until annotation persistence.
- A valid feedback event commits history and a station-scoped acknowledgement
  receipt atomically. An identical HTTP replay acknowledges success; a different
  payload with the same event ID is rejected.
- After several real broadcasts, two overlapping requests replay an actual early
  engine feedback event. Both acknowledge it without creating history/receipts,
  rewinding the current song or changing the public history ID.
- Independent negative tests reject a missing adapter key, missing feedback event
  ID, foreign media storage, foreign queue, foreign playlist and queue/media mismatch.
  Failed requests leave history and acknowledgement counts unchanged. A valid
  explicitly shared media location is accepted.

`--expect-unrepaired` records the original failure behavior when this harness is
used with accepted 5A application source. It is not a passing 5B qualification.
Historical reproduction uses a disposable checkout of `21f0b5d9b` with this test
directory copied in; the external autoloader is rebound to that checkout. Do not
reset the authoritative branch or replace accepted evidence to reproduce it.

## Deliberate limits

The scope is one unscheduled sequential local playlist, one engine and one MP3
Icecast mount. Scheduled calendar boundaries, real track requests, positive live
DJ broadcasting, remote storage, multiple engines/stations broadcasting, failure
recovery and sustained production load remain broader qualification work.
No packets or successful callback responses are deliberately dropped here; retries
are exercised with genuine HTTP replays, including concurrently after later playback.

The accepted engine's feedback identity is station/PID/counter based. The receipt
rejects conflicting reuse but does not add a new engine boot identifier. PID reuse
across restarts and receipt retention need broader lifecycle/recovery qualification.
The receipt deliberately does not expire acknowledgements automatically.

The existing engine overlaps transition windows even for the current `none` setting.
Spectral mixtures and nominal versus effective timing are recorded, not treated
as exclusive single-tone playback. Supervisor STARTING and RUNNING are distinct:
the public online flag can lag audible startup while the generated start interval
elapses. These observations do not authorize an engine or process-manager redesign.

Stop at the documented 5B review gate before proceeding to 5C.
