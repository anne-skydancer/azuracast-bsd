# M11 administrator dependency build batch 1

This is the first package-construction intervention gate. The engineering account verified the preserved checkpoint and prepared source inputs only. It has not invoked Poudriere builds or obtained new privileges.

## Reviewed inputs

- Poudriere: `poudriere-git-3.4.8`.
- Build jail: `freebsd151-amd64`, 15.1-RELEASE-p8/amd64.
- Base ports: `default`, pinned at `a30068d7f5bed23d68a3fdf398fa4cae82498cdc`.
- Input archive: `/home/anne/.cache/azuracast-qualification/application/milestone11/m11-dependency-overlay.tar.gz`.
- Archive SHA-256: `a2ee41842445cd84cd555a7c7332095b6bcf769c153767e8938fede2c00f209f`.
- Administrator script: `build/ports/m11-administrator-dependencies.sh`.
- Script SHA-256: `fb30a249bd7f3e17b56d993690bb950e97589466715a5188682673ee14c217d5`.

The archive was generated twice with identical bytes; this describes the **ports input archive only**, not package reproducibility. Native make reports `icecast-azuracast-2.5.0_2,1` at `audio/icecast-azuracast`. Applying its port patch to the verified original Icecast archive produces exactly the accepted patched `src/admin.c` bytes. See `icecast-overlay-input-tests.json`.

The new name/origin prevents a stock Icecast package from satisfying the repaired dependency. It necessarily conflicts with stock Icecast because both own the same files, not unrelated system packages. The standalone Icecast/SFTPGo rc services must not become competing owners of later application-managed instances.

## Administrator action

Run these commands **as the administrator inside build-bsd**, not on the production host. Copying/checking the script first freezes the exact reviewed batch under administrator ownership. Do not execute it through the unprivileged account or add sudo/doas permissions.

```sh
install -o root -g wheel -m 0700 /repos/azuracast-bsd/build/ports/m11-administrator-dependencies.sh /root/azuracast-m11-dependencies.sh
test "$(sha256 -q /root/azuracast-m11-dependencies.sh)" = fb30a249bd7f3e17b56d993690bb950e97589466715a5188682673ee14c217d5
/bin/sh /root/azuracast-m11-dependencies.sh
```

Run the final line only if the checksum test succeeds. The reviewed script:

1. Checks root identity, Poudriere version, exact base-ports HEAD and tracked cleanliness.
2. Copies and verifies the archive under root-owned `/usr/local/poudriere/m11-inputs` before extraction; source-cache changes cannot then alter the extracted snapshot.
3. Creates root-owned `/usr/local/poudriere/ports/azuracastm11` and registers that additional null-method overlay. It does not update or patch `default`.
4. Calls:

```sh
poudriere bulk -j freebsd151-amd64 -p default -O azuracastm11 \
  -z m11deps -J 2:1 -t \
  -f /usr/local/poudriere/ports/azuracastm11/dependency-origins
```

The origin list contains only `audio/icecast-azuracast`, `ftp/sftpgo` and `archivers/zstd`, with their native dependency closure. No vulnerability check is disabled. `-t` requests native ports leftover checks; it is not functional SFTP or installed application qualification.

## Expected observations

Poudriere should produce the repaired Icecast package, SFTPGo 2.7.6_3, zstd 1.6.0 and required build/runtime dependencies in the dedicated `m11deps` set. Preserve the reported build/log/repository paths and outcome. Report any failure/skip/ignored port without overriding checks. Package hashes/manifests, actual dependency options, vulnerability results and native package regressions will be inspected afterwards.

No application or dependency package is installed into build-bsd. No service is enabled, PostgreSQL cluster initialized, M9 fixture touched, system package replaced, production resource modified or Git push performed. This batch does not include Centrifugo, the main application package, Valkey or final installed qualification; their reviewed inputs follow separately.

## Failure and reversal

If the foreground build must stop, interrupt that invocation with Ctrl-C and allow Poudriere to clean its own temporary builders. Preserve logs, frozen source inputs and completed packages for diagnosis. Do not kill unrelated jails or remove M9 mounts. A checksum, version, dirty-tree or preexisting-target failure stops the batch before bulk construction; inspect it rather than bypassing the guard.

There is no installed application to roll back. The newly registered null overlay can later be unregistered with `poudriere ports -d -p azuracastm11`; null-method unregistering leaves its source directory available for evidence. Do not recursively remove datasets or other ports trees. Retry instructions will be specific to the observed failure; the batch intentionally does not overwrite preexisting frozen targets.

A separate disposable installation qualification jail remains to be identified/provisioned by the administrator before package installation or actual boot/privilege-drop qualification. Build-jail readiness does not establish that installation environment.
