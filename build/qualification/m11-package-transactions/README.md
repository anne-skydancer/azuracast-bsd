# Corrected application package transactions — preparation only

No build, package construction, installation, service control, jail restart, privilege/approval change or Git push has run. The accepted initialized jail and native broadcasting evidence are unchanged. No user action is requested now.

## Proposed scope and final state

After independent review and Anne's separate authorization, one detached root job on Gatekeeper constructs two corrected application packages in build-bsd and performs these transactions ONLY inside azuracast-test:

1. Install corrected base, incorporating the TWO already-qualified live runtime repairs.
2. Replace it with its same-source, same-schema `_1` revision.
3. Roll back to that SAME corrected base, leaving corrected base installed and broadcasting.

Rollback means a same-source package revision reversal. It is not a database/schema downgrade, data restoration, rollback of the runtime fixes, or installation of the old buggy dae package. That old archive is used ONLY to verify the current registered manifest and unchanged payload before the first transaction. All110 runtime packages remain untouched. No full installer, bootstrap, fixture/SFTP setup or jail cycle is replayed.

## Provenance and input comparison

Runtime source31616223bdb5602f47707e071496674cac176d2e includes the qualified renderer/proxy template and retry fixes. Packaging tools remain23cb9b08d25b979279d1b47776ad3a8818676c89, independently pinned by SHA. Qualification has its own committed revision. Vendor/frontend/notices and110 dependency/engine/helper archives are reused exactly; no Composer/frontend/compiler invocation or stage-only builder is used in preparation.

The full source export adds package_archive.py and changes two embedded distribution utility files, two qualified runtime files and generated .gitinfo. Composer/frontend lockfiles and other runtime sources are unchanged. The actual archive member diff is frozen. Expected package inventory is14460 files (previous14459 plus one embedded packaging helper). Input hashes are real. Future output package hashes are explicitly null until the separately approved native constructor produces and validates them; no previously built old archive is represented as corrected output.

## Future preflight, backup and transaction boundaries

The host verifies exact jail roots and the accepted boot marker, preserves host configuration, consumes a distinct exclusive one-attempt marker, privately copies the fixed hash-bound bundle, rejects unexpected/nonregular/duplicate paths and verifies its complete ledger/tool hashes. It constructs before touching the installed application. All constructed archive hashes and native normalization/hook/payload receipts are recorded, then copied and reverified for transactions.

Read-only preflight compares all110 installed runtime metadata/payloads against the frozen archives, including LLVM-specific options, actual file checks and the accepted native license normalization. Drift fails closed: no dependency repair/reinstall is attempted. Current application metadata must equal the exact registered old archive. Every application file/mode/root identity must match that archive EXCEPT the two explicitly pinned qualified live deltas; the entire payload is not ignored, and the old normal pkg checksum check is not falsely required to pass.

Application readiness, source-defined storage configuration, original account/key/library records and actual history are observed before changes. Local DB identity is required to be azuracast/127.0.0.1:5432 as application role azuracast. The app is then stopped through its installed native service. PostgreSQL and Valkey remain under existing ownership and are not restarted/reconfigured. While the app is quiescent, private backups cover a PostgreSQL custom-format logical dump (readable inventory checked), application data, current package registry and exact installed code/wrappers including the two live deltas. Backups and secret-bearing logs stay root-private. Backup failure stops before any transaction; it may leave the application intentionally stopped and is reported as such.

Each package replacement invokes existing native lifecycle hooks; stop failures prevent replacement. Post-install creates/validates existing identities/directories without bootstrap or automatic activation. Exact new app metadata/payload and root modes are verified; then the installed native service starts. Each of the THREE transaction states must pass existing readiness, original four MP3/HLS24-sample-second listener assertions, source-defined configuration, protected records, schema/migration-definition fingerprint, public now-playing and new persisted history. Master/media/TS HLS readiness is retained. Usage and playlist progress remain observations. Runtime110 verification is performed before the first and after the final transaction, not unnecessarily repeated at every intermediate state.

No ordinary app account gains root or arbitrary command access. No new doas policy/SSH grant/daemon/rearm of earlier attempts is introduced. One reviewed manual authentication launches the fixed root job. Read-only bounded progress/results are exported through anne in build-bsd; original data, registry, code, package archives, root backups and all previous evidence remain.

## Failure and recovery contract

One attempt, at most three intended transactions; no automatic retry, package rollback, bootstrap, data restoration, registry replacement, reset/rearm, broad kill or jail/service force operation. Status records exact attempted phase, completed/verified variant, last successful start, stop intent, exit codes/durations and future build hashes. A failed/interrupted job preserves everything. Existing hard-NFS kernel I/O limitations apply: no claim that stalled kernel/package I/O can be safely forcibly cancelled.

If construction/preflight fails before app stop: live system remains untouched. If backup fails after stop: no package transaction has occurred; verify the preserved current payload and authorize only an ordinary native service start as the targeted recovery. If a transaction or later check fails: do not infer package registry, payload or service state; inspect the exact private phase logs plus exported status, compare the protected baseline, and prepare one narrowly reviewed recovery. A corrected-base reinstall may be proposed only with its built SHA/strict payload proof and explicit approval. Never restore only the package registry or overwrite live database/application data automatically. Logical DB restore or physical file restoration requires a separate data-recovery decision and preserves the failed state first.

## Remaining limits

Same-source/same-schema transactions only. This is not cross-release migration rollback, database performance/security acceptance, production release, optional web-bootstrap implementation, SFTP public-key/session-revocation parity, Centrifugo full feature qualification, live recording, bounded PCM/resource/endurance qualification or storage/network expansion. Preserve all prior advisory/dependency limitations. No production deployment or push. Final independent review must examine all executable sources, script hooks, payload/member diffs, dependency manifests, bound inputs, backup/recovery boundaries and the NOT_ENABLED handoff together before any execution.
