# Native audio timing qualification

Run on authoritative FreeBSD as the unprivileged qualification account. Use the existing private M6 profile, M7 engine target, patched private Icecast and retained Composer vendor cache. No deployment services are discovered or modified.

See [the native commands and evidence map](../../audit/2026-12-05/milestone-7/QUALIFICATION.md) and [the playback timing contract](../../audit/2026-12-05/milestone-7/TIMING-CONTRACT.md).

- `offline.py`: deterministic decoded frame counts and transition samples; no wall-clock broadcasting.
- `run.py`, `setup.php`, `checks.py`, `analyze.py`: actual PHP scheduler, PostgreSQL, authenticated callbacks, native engine and decoded MP3/AAC listeners. The scheduler runs while Supervisor's start request waits. No manual queue rows or substituted callbacks.
- `regressions.py`: explicitly selected candidate/preserved engines and private dependencies for accepted controls. `--timeline-contract` checks the versioned lifecycle invariants in `lifecycle_control.py` while retaining the other broadcasting/workflow assertions. `--legacy-engine` runs the original counting assertions against the preserved M5E engine.

`audio-correlation.json` records exact source/output occurrence coordinates, dominant-tone listener intervals and monotonic observation uncertainty. The public timeline is emitted PCM, not a universal speaker-time correction. Full frontend/offline-asset packaging and extended endurance remain separate gates.
