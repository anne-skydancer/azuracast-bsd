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

## Endurance stages

```
python3.12 tests/Consolidated/run_endurance.py CACHE --duration 3600 \
  --engine PRIVATE_BINARY --icecast PRIVATE_PATCHED_ICECAST
```

This extends the unchanged 5D endurance assertions to one hour. Its short-signal workload
is a controlled comparison stage, not representative long-form music qualification.
Only the private engines and encoder children receive `MALLOC_CONF=stats_print:true`;
FreeBSD jemalloc emits exit statistics. No sampling profiler or process suspension is used.
Cache/PG read-only observations, raw metrics, original decoded listener audio and allocator
statistics distinguish live allocations, retained resident pages and cache population.

Six-hour and 24-hour stages remain separate gates, following review of shorter resource
trends and representative-workload prerequisites. A one-hour pass cannot close those gates.
No fixed feedback deadline or capacity, audio graph, scripting or encoder architecture is
changed by these qualification adapters.
