# Addendum to Engineering Decision Memorandum No. 4

Received from the user on 3 December 2026. This supplements the memorandum's deployment arrangements and establishes the default; optional remote adapters remain part of the compatibility contract.

> **Self-contained storage default:** Keep all required application state, PostgreSQL data, station media and recordings within the jail’s filesystem tree. Separate ZFS datasets are optional backing storage. Normal operation must not require a NAS, cloud storage or another storage server. Preserve remote storage adapters as optional capabilities.

The host retains pool administration. Optional datasets may be mounted at paths in the jail tree or explicitly delegated under the arrangements in Memo 4. Dataset backing does not create a required external storage service. PHP and the audio engine consume ordinary paths and do not administer pools.

For the successor's default deployment, the PostgreSQL service and its persistent data must be available within the jail. PostgreSQL remains a migration workstream: this decision does not imply the current MariaDB-dependent application has already been migrated.

Qualification must demonstrate a complete default installation, restart and backup restoration without NAS, cloud storage or another storage server. Optional remote-adapter failures must not prevent unrelated local-storage operation. Backup destinations may be configured externally, but they must not become dependencies for normal station playback.
