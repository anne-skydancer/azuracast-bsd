# Package reuse continuation — NOT EXECUTED

One authenticated Gatekeeper launch reuses and verifies the corrected registered application and engine packages, stops and resumes only AzuraCast-owned services, imports the existing protected wildcard certificate, publishes the dashboard/station routing and adds the two internal DNS aliases. The application restart briefly interrupts broadcasting. PostgreSQL, Valkey and jails remain running. No bootstrap, dependency reinstall, media deletion or playlist replacement occurs.

- Dashboard: https://radioskydancer.skydancerfamily.net
- Station: https://radio.skydancerfamily.net/public/radio_skydancer
- Listener: https://radio.skydancerfamily.net/radio.mp3
- Icecast port 8000 remains private; proxy-out receives only application HTTPS 9443 access.
- Certificate source: `/storage/proxy-out/tls/origin.crt` and `origin.key`. No private key is in this review artifact. Its managed application copy is intentionally available to the application service identity; shared-UID limitations remain.

Runtime source `4cd2747ed2b002a29a17d2b6f25d31023a134a7d`; orchestration `0dc3ce183cab6df5dff0e0491bef157b8304d15a`. The existing application archive is reused byte-for-byte; only a copy of the existing engine archive is converted to the strict dense format. Its final archive hash is recorded after normalization. No payload build occurs. Clean isolated engine binary: `b93318a1c2b1049c00da85330de2b1046663ccdc4296a7b64e91c62ae6890e46`.

Host SHA-256: `a4fb9cabb3868884fcabb68963234ae8f4ddef354c23e3984d14a27db7f53230`
Bundle SHA-256: `77f1bc9aa0321cbf01f832267a50d2a3720db91181ac1e5e06bc04106e08560a`
Authoritative frozen directory: `/home/anne/.cache/azuracast-qualification/application/milestone11/radio-combined-review.3o1cb_hv`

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
[ ! -e /root/radio-public-proxy-resume.once ]
source=/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/radio-combined-review.3o1cb_hv/host.py
work=$(mktemp -d /root/radio-public-proxy.XXXXXXXX)
install -o root -g wheel -m 0500 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = a4fb9cabb3868884fcabb68963234ae8f4ddef354c23e3984d14a27db7f53230 ]
/usr/sbin/daemon -f -o "$work/launcher.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached combined radio update: %s\n' "$work"
RADIO_COMBINED_UPDATE
```

Focused evidence: real certificate import/rejection/rollback tests, actual Vue readiness regression, native nginx syntax, clean isolated release engine process regression and 138 passing release tests (2 ignored), complete package metadata/payload checks, frozen byte ledger. Full installed public MP3/HLS decoding, private Icecast denial, exact installed package verification and catalogue/SFTP/environment preservation run together in this batch. Final production soak/security limitations remain; this is not a new release-candidate acceptance.

## Confirmed failure and targeted repair

The preserved hVB5nlWr traceback stops at `_checked_member`: `ValueError: Unexpected device or sparse archive metadata`. A native writer fixture reproduces regular GNU sparse 1.0 output. The new input adapter checks the exact qualified engine path, size, mode, timestamp, extent geometry and complete reconstructed SHA-256, preserves manifest bytes and requires independently validated dense output. Empty absent hook metadata is accepted only when no hooks are expected; required hooks remain exact. Direct ELF libraries and target libc's transitive libsys are checked explicitly.

No application or engine payload is rebuilt. The existing application archive is reused unchanged with SHA-256 `6e67d459c3805d9f4d49d07e18321b501da213db985a55ff3a3b68495bf75711`. Original engine archive SHA-256 `4311bfe60e8dd0a00d7ec9e351faebec8786fe6f1b6cb208e76293949f3f4215` is copied before canonicalization; the original is retained. The final normalized engine archive hash is recorded at execution. The binary stays `b93318a1c2b1049c00da85330de2b1046663ccdc4296a7b64e91c62ae6890e46`.

The continuation verifies both exact prior failed results and their original markers before creating `/root/radio-public-proxy-resume.once`. No marker is removed or reset. It then completes only the pending registered package update, certificate import, proxy/firewall/DNS publication and preservation/playback acceptance. No bootstrap, fixture creation, dependency reinstall or jail reboot occurs.

One-command Gatekeeper authentication wrapper (instead of the inline block, never both):

```zsh
doas /bin/sh /home/anne/run-radio-update-resume.sh
```

Wrapper SHA-256: `00d05960fb3763c70520d70f21472ce9b545e40b423713d54b72124145831279`.
