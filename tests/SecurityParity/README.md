# M6 focused native security qualification

Run from the authoritative FreeBSD checkout as the unprivileged qualification account.
Use explicit private cache, vendor, accepted engine and repaired Icecast paths. `run.py`
owns its PostgreSQL, Valkey, PHP-FPM, nginx and temporary Supervisor processes; it never
connects to a deployment database. It runs actual application middleware and persists
negative and positive results. `--reproduce` is exclusively for the accepted pre-repair
source in a detached, private native worktree; it is not a security pass.

```
python3.12 tests/SecurityParity/provision_profile.py INPUT_CACHE NEW_PRIVATE_OUTPUT
python3.12 tests/SecurityParity/run.py PRIVATE_OUTPUT/profile --vendor VENDOR/autoload.php --engine ACCEPTED_ENGINE --icecast REPAIRED_ICECAST
python3.12 tests/SecurityParity/external_runner.py PRIVATE_OUTPUT/profile/bin/php VENDOR/autoload.php RESULTS.json
```

The provisioner preserves its input, pins the zstd 1.6.0 archive, backports the upstream
POP3/IMAP control-character checks to the copied Python standard library, and reproduces
both original injection cases before testing denied and valid commands. It does not
install packages. Python's package version remains 3.12.16_1: broad package-feed matches
must be recorded with the source-backport evidence, never hidden by a fabricated version.

`ExternalHttp` is for station-controlled destinations. Internal service traffic retains
its separate client. The upstream `filter_local_user_urls` setting is administrator-only
and defaults to true. Deliberately disabling it permits private destinations; HTTP
redirects remain disabled. DNS answers are validated and pinned for the cURL connection.

Forwarded URI headers are ignored unless the actual network peer is an exact address
listed in `TRUSTED_PROXY_IPS`. A trusted proxy must overwrite client-supplied forwarding
headers. Account recovery uses the configured public base URL and retains the second
factor. These contracts apply under any future backend language.

The inherited functional assertions remain unchanged. This harness does not rehabilitate
the legacy framework or replace listener evidence for broadcasting qualification.
Long endurance is deferred until a frozen release candidate.
