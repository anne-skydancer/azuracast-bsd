# Release-candidate qualification environment and seven-day plan

5 December 2026. Planning only: no jail, host policy, infrastructure or long run is created
by M6. Ordinary development/build work must continue independently of the final candidate.

## Separate native environment on the same host

Use a dedicated native qualification jail or equivalently isolated native environment,
with its own persistent filesystem tree, service identities, PostgreSQL data/socket/port,
Valkey state, Icecast/HLS outputs, logs and listener captures. It must not share development
state, production credentials/databases or mutable build/vendor directories. A dedicated
VNET jail is consistent with the governing directive, but administrator provisioning and
any CPU/memory/network allocation changes require separate authorization.

Use native host mechanisms to reserve appropriate resources where practical, and record
ordinary host build activity and contention. Separate services/state alone do not prove
resource isolation. Do not compare recovery latency across different host load conditions
without recording those conditions. No production service or infrastructure database is a
qualification dependency.

Development may continue in its authoritative checkout. The candidate runs from frozen
package/artifact inputs in the separate environment, never from that changing checkout.
No code reload, package update, dependency resolution, rebuild or test-harness substitution
may silently alter the candidate during the final run. Keep candidate application files
read-only where compatible; persistent queues, media, receipts and logs have separate
writable directories.

## Candidate identity and entry conditions

Freeze source revision, dependency/source/backport identities, package manifests, binary
and asset hashes, schema/migration version, configuration, FreeBSD/kernel/ABI, service
versions, workload media hashes/licences and exact instrumentation/harness commands.
Install from reproducible native artifacts. Complete native service/installation/recovery
implementation first; this plan is not approval to make temporary Supervisor permanent.

Complete focused functional/security regressions and the planned staged one-hour, six-hour
and 24-hour workloads only at release-candidate maturity. Establish quantitative resource,
capacity, audio-continuity and recovery criteria from the supported workload and resource
budget before the final test, rather than inventing thresholds after observing results.

## Final seven-day uninterrupted broadcast

- Run for **604800 consecutive monotonic seconds**, with the qualified candidate unchanged.
- Include independent and explicitly shared station libraries, representative licensed
  long-form music, varied durations/sample rates/channel layouts and supported input
  codecs, plus deterministic controls that allow audio/timing correlation.
- Exercise ordinary schedules/boundaries/timezones, requests/cooldowns and concurrent
  listeners. Maintain actual continuous decoded listener capture and periodic retained
  audio segments with hashes; separate HLS delivery buffering from acoustic elapsed time.
- Record CPU, RSS/live allocation/allocator retention, descriptors/processes, Valkey
  allocations/key behavior, PostgreSQL relation/index sizes, queue depths/age, receipt and
  outbox growth/disposition, metadata consistency, silence and accumulated timing drift.
- Correlate media/playlist/queue/history/event identifiers with observed audio and public
  publication. Preserve clocks, sample counts, measurement resolution and host workload.
- Define whether an injected recoverable failure is compatible with the uninterrupted
  broadcast objective before the run. Extended destructive/outage scenarios can have
  their own preceding RC tests; do not redefine a broadcast interruption as continuity.
- Keep logs/metrics bounded and their rotation/retention measurable. Hash the candidate
  artifacts at entry, periodically and at exit. Keep an audit trail of every action.

A required implementation/dependency change creates a new candidate and restarts the final
seven-day qualification after its focused regression gates. A reboot or unqualified
artifact change invalidates an uninterrupted-run claim. Preserve failed-run evidence and
report it separately; do not concatenate shorter runs into seven days.

## Review and release boundary

Report functional results, resource trends, acoustic continuity, timing/metadata accuracy,
recoveries, security disposition, deviations and residual limits separately. A seven-day
pass is bounded evidence, not proof of unlimited stability or authorization to deploy.
Production installation, host/jail changes and Git push require their own explicit approval.
