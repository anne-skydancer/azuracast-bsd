# Combined radio update — NOT EXECUTED

One authenticated Gatekeeper launch constructs and verifies the corrected registered application and engine packages, stops and resumes only AzuraCast-owned services, imports the existing protected wildcard certificate, publishes the dashboard/station routing and adds the two internal DNS aliases. The application restart briefly interrupts broadcasting. PostgreSQL, Valkey and jails remain running. No bootstrap, dependency reinstall, media deletion or playlist replacement occurs.

- Dashboard: https://radioskydancer.skydancerfamily.net
- Station: https://radio.skydancerfamily.net/public/radio_skydancer
- Listener: https://radio.skydancerfamily.net/radio.mp3
- Icecast port 8000 remains private; proxy-out receives only application HTTPS 9443 access.
- Certificate source: `/storage/proxy-out/tls/origin.crt` and `origin.key`. No private key is in this review artifact. Its managed application copy is intentionally available to the application service identity; shared-UID limitations remain.

Runtime source `4cd2747ed2b002a29a17d2b6f25d31023a134a7d`; orchestration `59e33f1f33865686aab136ca7abe4a3324ba6279`. New package hashes are produced and verified during construction, not invented in advance. Clean isolated engine binary: `b93318a1c2b1049c00da85330de2b1046663ccdc4296a7b64e91c62ae6890e46`.

Host SHA-256: `fc748908253aedfb48df8994a169eb12efb6ea8b4773386bc7f0117adba9d329`
Bundle SHA-256: `09ef8695d3c6c3b90a982691e1fb8d3f35d84e12151b1e740926c7f9b11ebd27`
Authoritative frozen directory: `/home/anne/.cache/azuracast-qualification/application/milestone11/radio-combined-review.0jv1f9ht`

Before DNS publication, a failed activation attempts restoration of this job's prior packages and selected configuration only, subject to verified process quiescence. After DNS publication, a failed final check retains the corrected state and evidence for review. There is no automatic retry or marker reset. Exact original rollback archives are verified before stopping services. Routine playback/history changes are observed separately from stable catalogue and playlist membership checks.

Anne runs this once on Gatekeeper; Jackie then monitors exported `/repos/radio-public-proxy-<nonce>-*.json` directly. No log-copying step is required. Do not run any superseded service-readiness or package-component launcher.

```zsh
doas /bin/sh -s <<'RADIO_COMBINED_UPDATE'
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
[ ! -e /root/radio-public-proxy-v2.once ]
source=/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/radio-combined-review.0jv1f9ht/host.py
work=$(mktemp -d /root/radio-public-proxy.XXXXXXXX)
install -o root -g wheel -m 0500 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = fc748908253aedfb48df8994a169eb12efb6ea8b4773386bc7f0117adba9d329 ]
/usr/sbin/daemon -f -o "$work/launcher.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached combined radio update: %s\n' "$work"
RADIO_COMBINED_UPDATE
```

Focused evidence: real certificate import/rejection/rollback tests, actual Vue readiness regression, native nginx syntax, clean isolated release engine process regression and 138 passing release tests (2 ignored), complete package metadata/payload checks, frozen byte ledger. Full installed public MP3/HLS decoding, private Icecast denial, exact installed package verification and catalogue/SFTP/environment preservation run together in this batch. Final production soak/security limitations remain; this is not a new release-candidate acceptance.
