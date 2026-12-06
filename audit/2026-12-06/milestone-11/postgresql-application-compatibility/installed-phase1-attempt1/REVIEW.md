# Installed PostgreSQL phase1 — first attempt review

Archive SHA-256: `a995887ff83c37c19c142ee64713e9a92cce07d40833b6a757fb8bd622e76e98` (6,987,698 bytes). Read and selected text members copied without extracting or executing archived database payloads. Complete root evidence and private database files remain preserved in the original archive/live fixture.

## Successful installation and fixture controls

Installed inventory exactly equals the expected 75-package union of the 26 original packages and 62 candidate closure members. The batch reached its application phase only after package dependency/file checks and the exact installed inventory/identity checks succeeded. PHP 8.5.13_1 and PostgreSQL 18.7 run from normal /usr/local paths. The disposable cluster initialized, started, and created its non-superuser application role/fresh database. No ICU relocation helper was used. Shutdown returned 0, subsequent pg_ctl status returned 3 and postmaster.pid is absent from archived cluster state.

## Application test failure

The root phase and PHP fixture return 255. No application database assertion ran. AppFactory::createContainerBuilder invokes Plugins on the code root's plugins directory; the qualification source export omitted that directory. The frozen repository contains the empty `plugins/.gitkeep` file, but the selected source export omitted the entire plugins prefix. This is a demonstrated distribution-input/fixture-layout omission, not evidence of a PostgreSQL/JIT, ORM or migration defect. The same source export must not be reused as a complete application layout without restoring this requirement; the main distribution payload still needs its separate installation gate.

Reproduced against a copy of the exact staged source/fresh vendor using the existing private native PHP tool: missing directory fails with the same DirectoryNotFoundException. Restoring only the exact empty tracked placeholder permits application/container construction, all 36 mapping metadata loads and setup/migration command registration, with the DBAL connection still unconnected. Both outputs are recorded in review.json. The original bundle, original staging and target failure evidence were not modified by the local reproduction. This local precheck is not installed database qualification.

## Narrow reviewed resume

resume-layout.sh verifies original assertion/runner/application source hashes, the exact 75-package inventory and package checks. It adds only the required root-owned empty plugins placeholder in the dedicated target fixture, then reuses the unchanged test assertions, installed packages and m11pgqual account with a new private run directory/cluster. It neither reinstalls packages nor reinitializes the failed cluster. Original runs are preserved, and evidence includes both old/new private runs. No production/bootstrap service binding is implemented or altered.

Target application compatibility remains incomplete. Concurrent queue/feedback/reconciliation, outage/retry, controlled application setup interruption and full native bootstrap remain separate outstanding checks/gates.
