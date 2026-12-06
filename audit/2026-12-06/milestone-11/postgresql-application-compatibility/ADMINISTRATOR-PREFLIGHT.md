# Administrator handoff — read-only azuracast-test inventory

The qualification requires an inventory of the existing disposable target before an installation/test batch can safely be finalized. This operation creates private evidence files only. It installs no packages, runs no SQL or application code, and starts/stops/enables no service. It never uses the infrastructure PostgreSQL instance. The build account receives no additional privileges.

Source inside build-bsd:
`/repos/azuracast-bsd/build/qualification/m11-pg-application/preflight.sh`

SHA-256:
`f4a7d4159aced2b59a24f3c4a65dc7ccd06e98266bd5382f4b40d86fea27f968`

On Gatekeeper, as the administrator, using the previously supplied jail roots:

```sh
sha256 /jails/build-bsd/repos/azuracast-bsd/build/qualification/m11-pg-application/preflight.sh
install -o root -g wheel -m 0500 /jails/build-bsd/repos/azuracast-bsd/build/qualification/m11-pg-application/preflight.sh /jails/azuracast-test/root/m11-pg-app-preflight.sh
sha256 /jails/azuracast-test/root/m11-pg-app-preflight.sh
jexec azuracast-test /bin/sh /root/m11-pg-app-preflight.sh
```

Review the two hashes against the value above before executing. Preserve an existing destination script if one is unexpectedly present rather than overwriting administrator work; choose a fresh root-owned filename in that case.

The script prints the generated evidence directory, archive path and SHA-256. Missing PostgreSQL/PHP tools are reported as prerequisites, not application defects. It inspects only standard installed runtime/configuration locations and metadata of known database/data paths; it does not read application credentials or database contents. Process snapshots record command names, not argument strings. It discards inherited environment variables before collecting observations.

Please provide the completion output and place a readable COPY of the generated archive inside build-bsd at `/repos/m11-pg-app-preflight-evidence.tar.gz`, or report another new readable path. If that path already exists, preserve it and use a distinct filename. Preserve original root-owned evidence and its permissions unchanged. Do not install the candidate, initialize a cluster or change services as part of this preflight.

After reviewing the inventory, engineering will prepare the exact candidate package/data-fixture batch for administrator review and execution. Candidate hashes for the complete PostgreSQL/PHP closure are already recorded; no automatic package resolution against a moving external repository is proposed.
