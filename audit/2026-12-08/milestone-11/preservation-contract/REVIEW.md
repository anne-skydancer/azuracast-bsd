# M11 preservation assertion correction

The installed system remains initialized; no reinstall, bootstrap replay, fixture recreation or station-start replay is part of this correction.

## Demonstrated harness failure

The original initialized snapshot SHA256 is `e767b06c17957925ff73d94109d69d4878e12bcf427ecde9bb945b51a9c0f55f`. The later snapshot SHA256 is `3fb82adeaa36e62f6e833b4feb89e65240046e17570acbc83ad82fb91760ed05`. The administrator exported only these already-existing fingerprint documents; their originals and permissions were retained.

Every file fingerprint and five of six table fingerprints match. Only `storage_location` differs. No log rotation or jail cycle was reached. This does not yet prove the changed storage columns.

`backend/src/Entity/StorageLocation.php` maps `storage_used` as a nullable derived usage counter with AuditIgnore. `Sync/Task/UpdateStorageLocationSizesTask.php` and `Sync/Task/CheckMediaTask.php` update it during ordinary operation. Its inclusion in the immutable configuration fingerprint conflates runtime accounting with configuration preservation.

## Strict qualification repair

The read-only contract retains the original full table hash and requires reconstruction of that EXACT hash by substituting only null, zero or currently observed `storage_used` values. No row, path, owner, quota, credential or other field can change. Matching is bounded by 24 rows, one million candidate hashes and 60 seconds. Failure to establish the exact old hash stops before log rotation or boot; no database writes or ignored unexplained changes are permitted.

Only after that proof, stable configuration hashes exclude the derived counter while full legacy hashes and counter observations remain separately recorded. All other tables and protected file checks remain unchanged. The proof and safe snapshots are exported with the consolidated result.

## Focused regression evidence

Native unprivileged PHP regression `tests/NativeDistribution/storage_usage_proof.php` passes nine checks: exact old full hash reconstruction, retained other columns, rejection of path/quota/credential/id changes and missing rows, no private-field export, and mixed counter states. PHP syntax and Python compilation checked. This is a qualification harness correction, not an application payload change. Actual installed counter-only change remains subject to the live proof guard.

The remaining run performs only that guard, queue/history observation, log rotation, named azuracast-test shutdown/startup, and unchanged postboot four-listener/now-playing/new-history assertions. Previous successful installation, bootstrap, SFTP, station starts and 40-second audio evidence remain valid. Original consumed markers and attempts are retained.

## Search-order repair following actual sixteen-row execution

The hbGKdMF7 proof run stopped at the former 200000-state bound after1.407 seconds; no log rotation or jail cycle took place. Its exported safe snapshot confirms actual sixteen-row cardinality and counter distribution. The former null-first Cartesian traversal spent its budget on low-priority combinations before sparse changes. This is a demonstrated qualification-helper defect, not proof of application data loss.

The corrected traversal tests sparse counter changes first around the current and model-defined initialization bases. It retains exact full original-hash matching and every negative configuration/ownership check. Native fixtures now include sixteen rows with the actual observed counter distribution: two changed counters, four changed counters, and mixed historical nulls with existing nonzero usage. All pass, including the original path/quota/credential/id/missing-row denial cases. The two-counter case visits746 candidates in0.0047s. A zero-deadline negative test confirms unproven matches still stop. No dependency or application payload changes.
