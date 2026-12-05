# M9 disposable mount handoff — administrator only

Do not grant extra privileges to the build account. These operations are for the host administrator, restricted to the disposable build-bsd qualification tree. The agent will not execute privileged commands or touch production exports.

Resolve the host-side root directory of the existing `build-bsd` jail. Substitute that verified absolute directory for `<jail-root>` below; it must not be `/`. All remaining suffixes are fixed, prepared qualification directories:

```
mount_nullfs <jail-root>/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/source <jail-root>/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/rw
mount_nullfs -o ro <jail-root>/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/source <jail-root>/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/ro
mount_nullfs <jail-root>/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/source <jail-root>/home/anne/.cache/azuracast-qualification/application/milestone9/mount-fixtures/catalog/nested
```

These are administrator command templates, not a script: verify each fully resolved host source/target is inside the named build jail and private M9 fixture tree before executing it. No mounts should be made over production directories. Files remain owned by the build account.

If an existing disposable network export is available, provide a separate mount at the fixture tree's `network` directory and identify its protocol. Do not mount production exports or provision a new server merely for this test.

After the three nullfs views are ready, notify the agent. Initial tests will observe the actual jail mount table, read/write the rw view, reject writes through the read-only view, and validate the nested mount declaration. A later coordinated phase will ask the administrator to unmount **only** `catalog/nested`, then remount that same disposable source. The build account will not perform mount/unmount operations. Do not unmount it before the observation phase is ready. Directory rename and permission fixtures are recorded separately and are not represented as mount tests.
