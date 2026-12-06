# M11 candidate runtime build handoff

This batch constructs candidates only, inside build-bsd. It does not install or activate anything. It does not complete the application distribution. Preserve the existing m11deps overlay, repository and installed evidence unchanged.

Prerequisites: administrator-controlled Poudriere3.4.8; existing freebsd151-amd64 jail; unchanged default ports commit a30068d7f5bed23d68a3fdf398fa4cae82498cdc. Review candidate deviations and outstanding qualification in README.md before execution. If any input, directory or set already exists unexpectedly, stop and inspect rather than delete or overwrite it.

Source script: `/repos/azuracast-bsd/build/ports/m11-administrator-runtime.sh`.
Script SHA-256: `dd38af2eb848536e7e6d23900a32027d770ececc97a32c63c6b24bf7e7b7a137`.

Frozen overlay input: `/home/anne/.cache/azuracast-qualification/application/milestone11/m11-runtime-overlay-v1.tar.gz`.
SHA-256: `68acfb13750df0dc88f4c5ad9f447ec0c50041e86e80e0254fb70ac027cfbd93` (11,126 bytes).

Review the script, verify its hash, and copy it into an administrator-owned location before execution. For example, inside build-bsd as administrator:

```sh
sha256 /repos/azuracast-bsd/build/ports/m11-administrator-runtime.sh
install -o root -g wheel -m 0500 /repos/azuracast-bsd/build/ports/m11-administrator-runtime.sh /root/m11-administrator-runtime.sh
sha256 /root/m11-administrator-runtime.sh
/bin/sh /root/m11-administrator-runtime.sh
```

The script freezes and hash-checks the overlay under root-owned m11-inputs, creates only the new azuracastm11runtime overlay and set-specific configuration, then invokes Poudriere bulk with `-z m11runtime -J 2:1 -t`. The set is `/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11runtime`. No vulnerability-audit bypass is used. It refuses to overwrite an existing overlay, configuration, frozen archive or candidate repository; an interrupted build requires a reviewed resume procedure.

Report queued/built/failed/skipped counts, full log path, repository path, effective options, audit outcomes, dependency versions and any deviation. Retain all failed-build evidence. Candidate packages are not yet authorized for installation into azuracast-test; a complete reviewed package closure and installed-test batch will follow. Do not install anything into build-bsd.

Only shell syntax, help and rejection of the ordinary build account were exercised by engineering. Poudriere construction has not been executed by engineering.
