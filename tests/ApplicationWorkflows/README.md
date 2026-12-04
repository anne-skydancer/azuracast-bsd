# Milestone 5C — native scheduling, requests and authorization

This extends the accepted 5B application harness without modifying it. Real PHP
selection, PostgreSQL persistence, authenticated callbacks, the preserved Rust
engine, existing encoder, private Icecast, decoded listener audio, feedback and
public now-playing are exercised together. No callback response is substituted
and no broadcast queue entry is constructed or inserted by the harness.

## Reproduction on authoritative FreeBSD

Use the existing unprivileged qualification account and external caches:

```sh
python3.12 tests/ApplicationWorkflows/verify_native.py \
  "$HOME/.cache/azuracast-qualification/application"
python3.12 tests/ApplicationWorkflows/run.py \
  "$HOME/.cache/azuracast-qualification/application" --order sequential
python3.12 tests/ApplicationWorkflows/run.py \
  "$HOME/.cache/azuracast-qualification/application" --order shuffle
python3.12 tests/ApplicationWorkflows/run.py \
  "$HOME/.cache/azuracast-qualification/application" --order random
python3.12 tests/ApplicationBroadcast/run.py \
  "$HOME/.cache/azuracast-qualification/application"
python3.12 tests/Broadcast/qualify.py \
  "$HOME/.cache/azuracast-qualification/broadcast"
```

Provisioning prerequisites remain in `tests/Application/README.md` and
`tests/ApplicationBroadcast/README.md`. The preserved M4 release binary is required;
its hash is checked before running. The runner refuses root and deployment
`azuracast.env`, discards inherited database settings, owns a new socket-only
PostgreSQL instance with a non-superuser application role, and uses temporary
loopback services. `--port` and `--vendor` remain configurable. No infrastructure
database or rc services are used. Supervisor is temporary qualification tooling.

Each run is under the external application's `workflow-runs` directory;
`latest-workflow-run.txt` locates it. Preserve `environment.json`, source hashes,
versions, results and decoded audio together. Never publish `fixture-private.json`,
service configurations containing credentials, database directories or API keys.
The static checker uses the repository's existing PHPStan type baseline and scans
the installed real gettext function definitions; it does not invent application
function signatures.

## Tests and evidence

`matrix.php` executes real persisted scheduling and repository code for daily,
overnight, hourly and song/minute rotation, Dublin DST, Kolkata's half-hour offset,
single-track/loop-once rules, eligibility and all three order modes. Synthetic
instants test calendar rules without changing the host clock. Repository order
samples establish membership/permutations, not statistical uniformity.

`workflows.py` exercises actual application middleware, anonymous and scoped API
identities, DJ credentials/schedules, independent and explicitly shared libraries,
admin local-storage creation/path changes and media-copy callbacks. Parent-row
transaction gates overlap real HTTP submissions and separate PHP queue builders.
It checks cooldown, delayed/operator-priority requests, rejected selections,
foreign identifiers and feedback acknowledgement. `--diagnostics-only` runs these
without a listener. `--expect-defects` is only for the original pre-repair probes;
it is not an exhaustive historical reproduction switch for subsequently added cases.

Only the main station broadcasts. Normal rotation contains 330–770 Hz tones; 880 Hz
is request-only and 990 Hz belongs to a scheduled, single-track playlist prioritized
over requests. Every source is a real eight-second WAV imported through the media
repository. An actual anonymous request admits 880 Hz after cooldown. The scheduled
window starts at the next UTC minute. A 74-second decoded listener recording must
contain both distinctive tones and consecutive normal passages. Sequential order
is checked across cycles; shuffled/random membership is qualified without asserting
an exact random sequence. Other stations exist only for ownership and concurrency
probes. Positive DJ authentication is qualified; audible live DJ input is not.

`selection-queue.jsonl` captures predictions immediately after real queue building.
`http-events.jsonl` records actual callback requests/responses and redacts DJ
passwords. `state-transitions.json` captures database and actual public API states.
`correlation.json` separates predicted time, claim, cue, feedback receipt/history,
first observed publication and half-second decoded audio windows. Mixed transition
windows remain explicit. Listener offsets are not calibrated wall-clock latency.
The WAV retained in the audit is a container for original captured PCM.

Remote S3/SFTP/Dropbox adapter classes are inventoried; this harness does not claim
live remote-provider qualification. Local configurable storage and explicit sharing
use the existing upstream entity/adapter/admin mechanisms. Missing-mount protection,
remote outages, restart claim recovery, engine event identity/receipt retention,
startup online status and graceful Icecast shutdown remain explicit review items.
Lifecycle qualification belongs to 5D. See the 5C audit for measured results and
precise scope; do not infer production readiness from a passing functional harness.
