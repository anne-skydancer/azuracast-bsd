# CONSOLIDATED THIRD ATTEMPT — REVIEW ONLY, NOT EXECUTED

No execution request or ready-to-run promise is made by this document. Review the complete source/evidence package first. BOTH previous attempts are consumed and preserved; NEW explicit approval is required for one third attempt. No marker reset, automatic retry/rearm or user diagnostic is provided.

Read FULL-EXECUTION-REVIEW.md and NONMUTATING-DRILL.json. Actual kernel stat bits show the fixed TMP container01777, not0777; the source predicate safely supports0777/01777 with pinned no-follow descriptors and root0700 private leaf. Directory/file type, root ownership, other ancestor restrictions and exact single-link file/hash checks remain. Real bsdtar pin and exact native tar->bsdtar alias remain strict; other symlinks are rejected. The complete host/construct/transactions/backup/output paths were reviewed together, preserving unchanged evidence rather than repeating broad qualification.

The job verifies BOTH original marker contents, hosts and root-private terminal results before creating /root/m11-corrected-package-transactions-third.once:

| Prior | Root evidence | Program SHA256 | Terminal result SHA256 |
|---|---|---|---|
|First|/root/m11-package-transactions.3xmpYK7G|b2605c7a132dcbf72bca7b612c2e0fedf29a8928d3219e83d64d9f249306a808|1fdc7a1cef6b2f076cb823d53a408726efe5fd854d3b80387ed513a2c8deb985|
|Second|/root/m11-package-transactions.TXp0hJoU|012b448907b07d07090116ad19c1c34c11333d33c241604163335f9b3792de87|be45e2d59d92aeb45298f552e1baee16b940887a48a4d0baf249b92f3822a845|

Both must be failed freeze-validation/zero phases/no package hashes/no completed variants/no application stop. Any mismatch refuses. Private current reference contents and app/DB snapshots are not falsely marked as directly checked by the nonprivileged review; their mandatory root preflights remain. A real PostgreSQL schema-dump --no-password endpoint check is included BEFORE stopping the app; the full post-stop dump is also noninteractive. Dumps/logs/backups stay private.

Unchanged proposed transaction: build corrected base/_1 in build-bsd/root, verify actual pair, current data/runtime preflight, private backups, corrected-base -> same-source _1 -> corrected-base rollback in azuracast-test. Final corrected base. No old buggy package rollback, dependency installation, bootstrap/fixture replay, jail restart, data restoration, permission changes or infrastructure DB access. Real construction and functional qualification are unexecuted; output hashes remain unknown until then.

AFTER COMPLETE REVIEW AND NEW EXPLICIT APPROVAL ONLY, one complete authentication/launch block on Gatekeeper:

```zsh
doas /bin/sh -s <<'M11_REVIEWED_CONSOLIDATED_THIRD_ATTEMPT'
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
[ -f /root/m11-corrected-package-transactions.once ]
[ -f /root/m11-corrected-package-transactions-second.once ]
[ ! -e /root/m11-corrected-package-transactions-third.once ]
source=/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-consolidated-review.evjkus4f/host.py
work=$(mktemp -d /root/m11-package-transactions.XXXXXXXX)
install -o root -g wheel -m 0400 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = e3152bc0a9e549ab30f9122c1b818331884090ff61e2910515fde37fbc36d5c7 ]
/usr/sbin/daemon -f -o "$work/launcher.PRIVATE.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached reviewed consolidated third attempt: %s\n' "$work"
M11_REVIEWED_CONSOLIDATED_THIRD_ATTEMPT
```

The agent monitors the exact reported nonce via existing anne access to /repos/m11-package-transactions-<nonce>-* on build-bsd. No user log-copy/diagnostic errand is needed. A failure/interruption remains preserved; do not rerun or delete any marker. Existing kernel I/O/hard-NFS and recovery limits apply; no forceful safe-cancellation promise or automatic restoration.

Bundle SHA fa3d34f516f671bc1a2a988bdad19673cbcec7d3efe730f676a64968de60ebfe. Host SHA e3152bc0a9e549ab30f9122c1b818331884090ff61e2910515fde37fbc36d5c7. Manifest SHA 0ebcba016579034a7a5a60558ec70f8bc297289e5040daaf06545bfcba5019ba. approval.NOT_ENABLED is an inactive review digest, not a live approval. No doas policy/SSH grant or original frozen artifacts are changed.
