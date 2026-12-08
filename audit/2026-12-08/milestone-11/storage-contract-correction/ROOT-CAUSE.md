# Root cause: invalid installed preservation invariant

## Actual findings

The installed system and earlier installation/bootstrap/SFTP/MP3/HLS results remain intact. Three later runs stopped before log rotation or any jail cycle. Both bounded counter reconstruction attempts are superseded; no counter-preimage search is part of the corrected implementation.

The preservation action in tests/NativeDistribution/installed_slice.php hashed every storage_location field, including asynchronously maintained storage_used. StorageLocation.php explicitly marks this nullable derived accounting field AuditIgnore. CheckMediaTask and UpdateStorageLocationSizesTask update it during ordinary work. The original snapshot retained only a full-table hash, so it cannot identify historical field differences. Treating that hash as immutable configuration was the test's root defect; searching possible historical values was the wrong repair.

## Independent installed configuration proof

All sixteen expected storage records were independently reconstructed from the preserved baseline SQL, the required_mounts migration, production StorageLocation constructor defaults, Environment data paths, and the original sftp_slice.php and installed_slice.php fixture definitions. This includes the unused media record created before the explicit shared-library reassignment. No observed row data was copied into the expectation.

The reconstructed configuration SHA256 is 4e8b3647419ad89b94234a7a473aa62e5dccb39ee3d788d1fbee68a135e7dd7a. It exactly equals the configuration fingerprint already exported from the installed application. Every configuration column is covered: row identity, type, adapter, path, required mounts, quota and all remote-provider/credential fields. The only omitted column is storage_used, retained as a separate observation. Every original protected file and the five other table fingerprints also match the original baseline.

This proves the current storage configuration is exactly the source-defined fixture configuration. It does not claim retrospective knowledge of each historical counter value. Original full-table hashes, failed comparisons and all superseded evidence remain preserved.

## Root repair and meaningful coverage

The shared installed preservation action now excludes only storage_used from configuration hashes, consistently with its existing separation of playlist progress. The remaining-checks runner additionally enforces the explicit independently defined sixteen-row contract before rotation and again around boot. It uses no search and does not adopt observed configuration as its expected value.

Native regression tests load the production entity and verify every expected column/default. The independently reconstructed hash matches the actual exported installed fingerprint. Paths, adapters, credentials, quotas, mount requirements, row IDs, missing rows, unknown fields and invalid counters are denied; changing valid usage counters preserves configuration. No application/runtime package change is involved.

## Remaining execution

Only queue/history observation, log rotation, the named azuracast-test shutdown/startup and unchanged24-second four-listener/now-playing/new-history assertions remain. No reinstall, bootstrap, fixture, station-start or preboot40-second replay. All old attempts and markers remain. Root authentication is still administrator-controlled. This correction completes the implementation candidate; actual boot qualification is not claimed before execution.
