# Consolidated native qualification (5E)

FreeBSD is authoritative. All dependencies, databases, sockets and service processes
remain in the owned qualification cache. This is a review gate, not production approval.
Accepted M1/M4/5A/5B/5C/5D evidence and controls remain immutable.

## Controls

`controls.py CACHE --engine PRIVATE_BINARY --icecast PRIVATE_PATCHED_ICECAST` runs
M4, 5B, all three 5C selection modes and 5D faults without changing their assertions.
`run_readiness.py CACHE --engine PRIVATE_BINARY` retains the 5A database/readiness and
repository assertions. Its obsolete pre-5B concern diagnostics are superseded by the
current authenticated callback controls; a valid feedback identity restores the analytics
history precondition. Station fixture backend mode is explicitly persisted before HTTP.

`run_codeception.py CACHE --engine PRIVATE_BINARY --suite unit` runs the legacy unit
suite in a private test-tree copy. `--suite all` also attempts the legacy functional suite;
its failures are retained and are not represented as a pass. Private bootstrap configuration
provides the required container field and current Doctrine module name. Test assertions are
unchanged. The final Station entity is instantiated rather than mocked in its unit fixture.
The legacy functional suite requires further adaptation of immutable-entity fixtures,
Docker paths and frontend/browser assumptions; its constructor failures are not bypassed.

Also run the full Rust unit suite, both explicit native-codec tests, all 22 process
regressions, the native storage task/reference comparisons and staged local defaults.
Retired MariaDB integration and removed production technologies are not applicable controls.

## Revised resource qualification boundary

The revised M5E directive defers one-hour, six-hour and 24-hour runs until release-candidate
maturity. The previously started extended attempt was interrupted, its private services
stopped and its partial data retained as diagnostic evidence only. No endurance pass is
claimed. `run_endurance.py` now defaults to 300 seconds and refuses durations above 900;
no additional resource probe is required to complete the consolidated repairs.

The native Icecast overlay generator is separately validated against a pinned FreeBSD
ports snapshot and the accepted source patch. No Poudriere infrastructure or system
package installation is performed. Security dependency updates use isolated vendor/tool
caches, preserving accepted native caches and the Milestone 4 and 5D binaries.
