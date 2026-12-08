# Fresh-jail installation handoff — M11

This path installs the corrected native application package on a **fresh** FreeBSD15.1-RELEASE-p8/amd64 jail. It does not upgrade the initialized qualification jail. No Supervisor, system SSH media accounts, remote database, remote storage pool, Go orchestration or Lua is introduced. Required state/media default to ordinary paths within the new jail.

## What the installer does

One reviewed root job on Gatekeeper targets the one named, already-provisioned fresh jail. It validates its host root, hostname, IPv4, userland, architecture and isolated IPC. It rejects application data, competing services or preinstalled packages other than pkg. It copies and hashes the111 selected archives from the preserved package staging directory (110native dependencies/engine/helper packages plus the corrected app) and adds the pinned pkg bootstrap archive. Nothing is constructed or downloaded.

The proven existing installer metadata/license/payload verification body is reused unchanged. Every selected archive is checked against its frozen SHA256; installed metadata/options/dependencies/file manifests and actual payload checksums are verified. PostgreSQL18.7's name/version alone never determines whether runtime2 is installed. There is no automatic fetch, blanket upgrade or alternate database architecture.

The existing packaged `azuracast-bootstrap --defaults --no-interaction` owns the rest: persisted private configuration/credentials, dedicated local PostgreSQL role/database, current schema, Valkey, native templates/TLS, unprivileged services and readiness. It preserves the established OS/application ownership split. The installer does not implement a second database/schema/bootstrap coordinator.

It checks native service readiness/owners, the actual unauthenticated first-run `/setup/register` handoff, and byte-identical packaged JavaScript delivery. It enables the existing single native scheduler through cron. It creates no administrator, station, synthetic media or application account credentials on the user's behalf. Those are normal first-run UI steps, not an optional temporary bootstrap GUI.

## Administrator prerequisites

Provide one already-running empty jail, separate from build-bsd and azuracast-test. Required: FreeBSD15.1-RELEASE-p8 amd64, hostname/IPv4, readable base/devfs, local writable `/usr/local` and `/var/db`, isolated `sysvshm=new`, `sysvsem=new`, `sysvmsg=new`, and at least4GiB free for this installation (station media needs additional capacity). The handoff does not create jails, change host networking/firewalls/DNS, set quotas, grant privileges or enable host auto-start.

The first installation uses qualified unprivileged listeners: HTTP8080, HTTPS9443, mandatory SFTP2022, station allocation8000–8499. Port80/443 host binding/reverse-proxy policy is not silently changed. PostgreSQL5432 and Valkey6379 stay jail-local loopback; internal HTTP/control ports are not public listener requirements.

Keep the new jail reachable only by the intended administrator until first registration completes. The fallback TLS certificate is self-signed; use its HTTPS URL for first setup after verifying the endpoint. Public trusted TLS/DNS/reverse-proxy routing needs the administrator's deployment-specific choice. No credentials should be sent through a publicly exposed unclaimed setup page.

## Finish normal first-run setup and start broadcasting

After the one installation job reports passed, visit `https://<new-hostname>:9443/setup` from the trusted administration network. Create your administrator email/password in the registration page, create a station, then finish the site settings/base URL. No preexisting administrator or default password is required.

In the station, use its local media library, upload music in Media Manager or create an application-managed SFTP account and upload to port2022. For SFTP use the username/host/directory shown by the application's SFTP user page; do not create system SSH users. Wait for completed-file catalogue discovery. Add the tracks to an enabled sequential general-rotation playlist and start broadcasting from the station dashboard.

Use the dashboard's actual MP3/HLS listen links; do not guess station IDs, mount names, ports or paths. Listen through several track changes and confirm the public now-playing title follows the audible track and persisted station history advances. A service-ready result proves installation/readiness; it does not pretend that an empty library was broadcasting music. Existing native decoded-listener evidence remains valid in its documented scope. Fresh-jail audible playback is reported separately after actual station/media setup.

## Operations and failure

Installed layout: immutable code `/usr/local/share/azuracast`; private state/config/media `/var/db/azuracast`; environment `/var/db/azuracast/config/application.env`; dedicated PostgreSQL `/var/db/postgres/data18`. Do not put credentials in the package or authoritative source tree.

The root installation log/result remains in its named `/root/azuracast-fresh-install.*` directory. Bootstrap private stage logs and state live beneath `/var/db/azuracast/bootstrap`. Installation failures preserve partial work, credentials, data and logs. Do not erase state, repeat pkg replacement blindly, run --reinstall automatically, remove the attempt marker or reinitialize PostgreSQL. Review the recorded failing phase and resume the existing packaged bootstrap only under a deliberate recovery decision. No automatic rollback or data restore is performed.

Administrator lifecycle entry: `service azuracast status|start|stop|restart`. Application-facing control and the CLI share native lifecycle ownership; PHP has no root grant. PostgreSQL and Valkey retain their own OS rc services. Cron invokes the packaged scheduler and log rotation; do not add a competing scheduler, Supervisor or stock service owner for application-managed components.

Upgrade/rollback acceptance is a separate prepared submission. It is not executed by this clean-install handoff and is not substituted for clean-install evidence. Accepted M1–M10 evidence is retained. The corrected app archive is the existing completed package, SHA256 `1a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90`; runtime source31616223..., packaging23cb9b08... remain unchanged. No rebuild or Git push is needed.

This is an installation candidate, not an assertion that final production security/capacity/endurance gates have passed. Native recording, bounded decoded preparation, long-form mixed-codec/resource work, hard-NFS/UFS/provider compatibility and release qualification limits remain explicit. No extended endurance run is part of installation.

## Preparation and review

From the authoritative checkout, ordinary build account:

```
python3.12 -I build/installation/fresh-jail/prepare.py --jail <fresh-jail-name> --hostname <fresh-hostname> --ipv4 <fresh-jail-ipv4>
```

This only freezes the small reviewed scripts/plan, package-manager archive and exact existing archive pins; it never installs, builds, starts services or operates a jail. Preparation must use the actual reviewed target identity. The resulting handoff supplies one pinned administrator authentication/launch block. Do not execute it before review/explicit approval.
