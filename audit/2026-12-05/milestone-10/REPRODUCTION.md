# M10 reproduction and evidence index

Authoritative source is FreeBSD `/repos/azuracast-bsd`; Windows is a receiving mirror. Run only as the existing unprivileged qualification account. Do not install/enable the rc script, change system packages, point these commands at production databases, or access NAS media. Paths below describe the isolated qualification profile, not product defaults.

## Exact-source integrated native run

The final source revision and unchanged before/after hashes are in `native-final/exact-source.json`. Binary/dependency identities are in `native-final/dependency-versions-hashes.json`. The original M9 engine binary and patched Icecast are reused; engine source and Cargo lockfiles are unchanged. The final run has no Supervisor process and uses the private no-dev Composer vendor tree.

```sh
cd /repos/azuracast-bsd
qualification=/home/anne/.cache/azuracast-qualification/application
python3.12 tests/NativeLifecycle/run.py "$qualification/milestone6/profile" \
  --engine "$qualification/milestone9/engine-target/release/azuracast-engine" \
  --icecast "$qualification/milestone5d/icecast-source/icecast-2.5.0/src/icecast" \
  --vendor "$qualification/milestone10/production-vendor/autoload.php"
```

This provisions only disposable private PostgreSQL/Valkey/configuration/media fixtures and executes the actual PHP app, scheduler, workers, native owners, Rust, Icecast, encoders and listeners. It starts/stops a dynamic third station through actual interfaces. It interrupts only its own database/cache instances. The harness stops its owned stack in finally; it does not claim to stop every unrelated same-UID process.

Native helper build used `cc -O2 -Wall -Wextra -Werror -o <private-bin>/daemon-launch freebsd/native-services/daemon-launch.c`. It is not setuid and refuses root/set-id execution. Production installation/build hardening is an M11 handoff.

The private production vendor was installed with the qualified PHP/Composer:
`composer install --no-dev --no-scripts --no-plugins --prefer-dist --no-interaction`, using private COMPOSER_HOME, COMPOSER_CACHE_DIR and COMPOSER_VENDOR_DIR. No package versions changed. Commands and install output are archived separately. Source/dist metadata refreshed by Composer was restored to the exact accepted package identities.

## Focused controls

Always use a new output directory; an earlier shutdown intentionally leaves its admission fence closed.

```sh
python3.12 tests/NativeServices/run.py "$qualification/milestone10/new-focused-output" \
  --php "$qualification/milestone6/profile/bin/php" \
  --vendor "$qualification/milestone10/production-vendor/autoload.php" \
  --launcher "$qualification/milestone10/bin/daemon-launch"
```

`focused-final/commands.json` records actual arguments and exit codes. The separate concurrent restart/stop and invalid-restart driver is preserved under `reproduce/`; its results are in `focused-final/restart-*`. Existing core interim probes and Kea study commands remain in their original M10 folders.

## Accepted regression controls

```sh
# M4 standalone: no application lifecycle transport is substituted.
env SERVICE_LIFECYCLE_DRIVER=supervisor-comparison python3.12 tests/NativeStorage/regressions.py m4
# Historical application transport only, explicitly non-production.
python3.12 tests/NativeLifecycle/comparison.py 5b --timeline-contract
python3.12 tests/NativeLifecycle/comparison.py 5c --timeline-contract --order sequential
python3.12 tests/NativeLifecycle/comparison.py readiness
```

The new comparison launcher configures the environment, JSON negotiation and bounded initial HTTP retry; it preserves original assertions, database transactions, actual callbacks and listener decoding. Historical Supervisor is used only in those isolated comparisons, before the final no-Supervisor run. Earlier fixture failures remain archived with their corrections explained in `DEFECTS-AND-CORRECTIONS.md`. Expensive unchanged M9 administrative mount interruption cycles and endurance runs were not repeated.

Storage, catalogue and feedback protocol command lines, results and measured durations are in `accepted-regressions/commands*.json`. They cover protected catalogue identities, required/nested mount safeguards, atomic destination replacement, bounded staging and real PostgreSQL feedback/idempotency/ownership semantics. Accepted protected source/evidence preservation is recorded in `native-final/accepted-preservation.json`.

## Evidence interpretation

- `native-final/native-results.json`: 57 actual integrated checks, explicit observation timestamps and recovery measurements.
- `native-final/http-events.jsonl`: real application callback/control responses, sanitized; no substituted responses.
- `native-final/native-cli.jsonl`: administrative calls, timings and generation/process observations.
- `native-final/fixture-redacted.json`: station/media/playlist/frequency identities, without credentials.
- `native-final/*-arrival.json`, `*-decoder-restarts.json`, `*.pcm.gz`: actual decoded listener evidence. Gzip is lossless; raw PCM SHA-256 and sizes are in `decoded-audio-sha256.json`. The reused listener decodes mono signed 16-bit little-endian PCM at 8 kHz.
- `native-final/resource-observations.jsonl`: per-process CPU/RSS and numeric descriptor observations, distinct from procstat cwd/root/text reference entries.
- `native-final/final-native-state.json`, `independent-cleanup-audit.json`: final registry and independent metadata/launch-association residue check. Unknown environment vectors are reported rather than silently treated as proof of absence.
- `qualification-summary.json`: measured operation durations and focused resource snapshots. RSS sum double-counts shared mappings; it is not unique physical memory or a leak/plateau finding. HLS delivery/arrival time is not acoustic elapsed time.

Credentials and launch secrets are not published. Export validation includes the application's legacy `_pw` field names; unused fixture relay/streamer credentials are redacted as well. Private raw configurations, PostgreSQL data directories and private environment files remain outside Git. Their omission is deliberate; reproducible provisioning remains in the harnesses. No acoustic continuity is claimed through deliberate engine termination or whole-application shutdown.
