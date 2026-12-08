# SECOND ATTEMPT — REVIEW ONLY, NOT EXECUTED

The first separately approved attempt failed during freeze-validation before construction or application stop. That attempt and its consumed marker are preserved. This correction requires NEW explicit approval. It does not activate, reset/rearm or retry anything now. No user action is requested during review.

The corrected job uses the strict real /usr/bin/bsdtar pin and only the exact native tar->bsdtar alias. Every other approved transaction, backup, data, runtime and lifecycle contract remains. Future final state is NEW corrected base after corrected-base -> same-source _1 -> corrected-base rollback. The old buggy package is reference-only, never rollback. No dependency reinstall, bootstrap/fixture replay or jail restart.

Before creating the NEW /root/m11-corrected-package-transactions-second.once marker, the program validates:
- old marker content exactly /root/m11-package-transactions.3xmpYK7G plus newline;
- old root program SHA b2605c7a132dcbf72bca7b612c2e0fedf29a8928d3219e83d64d9f249306a808;
- old root-private curated result SHA1fdc7a1cef6b2f076cb823d53a408726efe5fd854d3b80387ed513a2c8deb985;
- failed freeze-validation, zero phases, no built package hashes/completed variants, no app stop.
Any mismatch refuses. The old marker/evidence is never removed, rewritten or rearmed. One new attempt only after review/approval; no automatic recovery or data restore.

AFTER NEW EXPLICIT APPROVAL ONLY, one complete authentication/launch block on Gatekeeper:

```zsh
doas /bin/sh -s <<'M11_REVIEWED_SECOND_PACKAGE_TRANSACTION'
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
[ -f /root/m11-corrected-package-transactions.once ]
[ ! -e /root/m11-corrected-package-transactions-second.once ]
source=/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-bsdtar-review.ew18_wy_/host.py
work=$(mktemp -d /root/m11-package-transactions.XXXXXXXX)
install -o root -g wheel -m 0400 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = 012b448907b07d07090116ad19c1c34c11333d33c241604163335f9b3792de87 ]
/usr/sbin/daemon -f -o "$work/launcher.PRIVATE.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached reviewed second package transactions: %s\n' "$work"
M11_REVIEWED_SECOND_PACKAGE_TRANSACTION
```

The agent monitors the exact new nonce through existing anne access to /repos/m11-package-transactions-<nonce>-* on build-bsd. No user log copying is needed. Construction remains root-controlled in build-bsd/root; installed transactions target ONLY azuracast-test. Inputs/evidence use protected /var/db. Secret-bearing backups stay root-private. Do not execute again if the job fails or the new marker exists.

Bundle SHA 4e372c057a011cf7c38be586544ab5c3ea5d75a932b7a0b9163ba9e76859c8ea. Manifest SHA f786d5cf3d6dec377731e20a63ff6e33c42c641ea2d478d4d242b69b32645ad1. approval.NOT_ENABLED is an inactive review digest, not a live approval. Future output package hashes do not exist yet; they are generated/strictly checked after authorized construction. No new doas policy/SSH grant, permission changes or earlier-attempt reset is part of this handoff.
