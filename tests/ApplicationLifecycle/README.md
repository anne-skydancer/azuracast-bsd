# Native lifecycle and recovery qualification

Run this harness as the unprivileged FreeBSD build account, with the authoritative
checkout and the existing external application/vendor and broadcast caches. It uses
real PHP application tasks, PostgreSQL, Valkey, application service APIs, the native
Rust engine, Icecast, HLS and temporary Supervisor. The only transport intermediary
is a transparent fault injector: it forwards the real callback request and response,
can reject before application execution, delay transport, or drop an actual committed
acknowledgement. It supplies no successful fixture callback responses.

## Private build and commands

```sh
python3.12 tests/ApplicationLifecycle/build_icecast.py \
  "$HOME/.cache/azuracast-qualification/application"
cargo build --manifest-path engine/Cargo.toml --release --locked --offline \
  --target-dir "$HOME/.cache/azuracast-qualification/application/milestone5d/engine-target"
python3.12 tests/ApplicationLifecycle/run.py \
  "$HOME/.cache/azuracast-qualification/application" --scenario faults \
  --engine "$HOME/.cache/azuracast-qualification/application/milestone5d/engine-target/release/azuracast-engine" \
  --icecast "$HOME/.cache/azuracast-qualification/application/milestone5d/icecast-source/icecast-2.5.0/src/icecast"
python3.12 tests/ApplicationLifecycle/run.py \
  "$HOME/.cache/azuracast-qualification/application" --scenario endurance --duration 900 \
  --engine "$HOME/.cache/azuracast-qualification/application/milestone5d/engine-target/release/azuracast-engine" \
  --icecast "$HOME/.cache/azuracast-qualification/application/milestone5d/icecast-source/icecast-2.5.0/src/icecast"
```

The Icecast builder verifies the pinned official 2.5.0 tarball and applies the two
listener-lock releases in `build/patches/icecast-2.5.0-admin-listener-locks.patch`.
It compiles in the private cache and installs/registers no system package. Its
headers/libraries are the recorded existing FreeBSD broadcast package set. The
optional `ICECAST_BINARY` environment setting follows the existing `ENGINE_BINARY`
path mechanism; the production default remains the normal native binary path.
Applying this dependency patch to a distributed package remains packaging work.

The runner refuses root, an in-checkout cache and a deployment `azuracast.env`.
It discards inherited database connection settings, initializes an owned socket-only
PostgreSQL database with a non-superuser application role, and uses temporary
loopback ports and owned service directories. It never uses infrastructure PostgreSQL,
rc services, real mounts, ZFS administration or additional privileges. Storage loss
is simulated by renaming an owned directory or changing its permissions.

## Workload and interpretation

Two independent local libraries feed two real engines, each with MP3/Icecast and
AAC/HLS output. Four independent FFmpeg listeners produce actual decoded PCM.
Application queue/now-playing tasks continue throughout. A third, non-broadcast
identity isolates actual middleware, authorization, concurrency and receipt-window
probes. Its explicitly shared media and synthetic callback submissions are protocol
tests, not claimed audible playback.

The 900-second workload spans three 300-second feedback retry windows and roughly
180 transitions per station. It includes a real track request every minute, including
expected duplicate/cooldown rejection, regular service/cache/database observations,
and actual receipt cleanup/expired replay checks after the first window. It is an
intermediate endurance qualification with short eight-second local signals, not a
production soak, representative long-form media/DSP benchmark or scalability claim.

Decoded PCM arrival timestamps and sample offsets preserve transport stalls; the
harness never inserts silence to bridge outages. During failure qualification a
listener decoder that exits is explicitly restarted, with exit/restart times retained.
This is consumer reconnect behavior, not proof that every client survives unchanged.
The uninterrupted endurance phase requires zero decoder restarts and zero unexpected
silent sample blocks, with separate bounds for MP3 delivery and HLS segment arrival.
Lossless archived listener audio must decode to the original PCM hash.

Metrics identify owned application/supervision/engine/encoder/database/cache
processes; qualifier/listener memory and CPU are not presented as production component
resource usage. Sampled `ps` utilization, cumulative CPU time, RSS, thread/process and
numeric file-descriptor counts, queue/receipt counts, PostgreSQL counters/relation
sizes and Valkey statistics are retained. Short-term allocator plateaus or stable
FD medians are not a proof of leak-free production operation.

## Feedback and queue contract

- A native boot has a random 128-bit nonce and millisecond start time; PID reuse does
  not reuse identity. Authenticated claim headers identify logical next-song requests.
- Failed/lost next-song responses retain their claim ID. PostgreSQL returns the same
  persisted row without changing its cue time. A newer boot fences older claims and
  recovers unplayed prepared rows under the existing station-row transaction.
- Versioned feedback identity fixes issue time, boot nonce and sequence before the
  first attempt. Only HTTP 200 with JSON `true` acknowledges a committed transaction.
- A dedicated station-temp outbox atomically writes/fsyncs admitted feedback before
  playback-start notification. It holds at most 64 records of at most 20 KiB each.
  A new boot drains the previous outbox before resetting prepared queue claims.
- Retry lifetime is 300 seconds from admission, enforced by the sender and receiver;
  future clock skew is limited to 30 seconds. Exhaustion/expiry is explicit and requires
  reconciliation. It is not an unlimited delivery or exactly-once physical-audio promise.
- PostgreSQL acknowledgement, history and receipt commit together. Matching retries
  do not duplicate history or rewind current state. Late unseen feedback is historical;
  a queue row retains its feedback identity after receipt pruning.
- Receipt expiration advances a persisted station rejection watermark in the same
  transaction. Expired events cannot recreate state after deletion, including after a
  clock rollback. Existing history cleanup also prunes offline-station receipts.
- Unversioned compatibility receipts are retained; they are not arbitrarily expired.
  Once a versioned boot owns a station, unknown unversioned events cannot create new
  receipts. Historical compatibility rows form a finite retained set; running a legacy
  producer indefinitely before upgrading is outside the bounded-growth contract.

Receipt-window protocol probes and real audio recovery are reported separately.
Engine notifications, predicted queue times, actual listener samples, history times,
acknowledgements and completed public API observations are distinct evidence.
The public API retains its existing five-second displayed playback-time adjustment.

Keep private fixture credentials, generated service configurations and database
files outside committed evidence. Preserve the accepted M4, 5A, 5B and 5C commits,
harnesses and immutable audit trees. Stop at the 5D review gate before 5E.
