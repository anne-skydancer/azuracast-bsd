# Initialized package transaction continuation — REVIEW ONLY / NOT EXECUTED

This is one coherent remaining-scope proposal, not current authorization. The real PostgreSQL functional proof is complete; see REPAIR-AND-FUNCTIONAL-PROOF.md and functional-evidence/. Independent frozen review and new explicit approval must precede authentication/execution. No administrator action is requested during preparation.

## Exact scope and preservation

No build or constructor is included. All113 existing archives are copied and SHA-verified from protected `/var/db/m11-transactions-inputs.VRh8kKAC` into new protected inputs:110 dependencies (verification only), two successfully built corrected app archives, and the original app reference. Runtime source31616223..., packaging23cb9b08... stay pinned. Qualification542dd383... advances independently. Old reference is used only to verify currently registered code plus the two qualified deltas; it is NEVER the rollback target.

Corrected base `1a12e7f1e51f4041e52b10ed642a708793de0c70dbaeae53537b97776945aa90` → same-source _1 `90a158a2567be01609068aa2d1c71fd5a4717c0aaf39df58ad1b81ffea2459cc` → SAME corrected base final. No bootstrap, fixture creation, dependency reinstall, jail restart, infrastructure DB, NAS, system permissions or doas policy changes. Temporary application stop/start through existing native transaction hooks is the only service-control scope. PostgreSQL/Valkey ownership remains unchanged.

Before the new once marker, host.py validates all THREE consumed markers, exact old programs/terminal result hashes, exact no-stop third phase state, both completed package hashes and pair proof. Third result SHA `a76454a4b02740f349c91782b0993ec139a1bb3ff86001d515371101b2b78a84`, root `/root/m11-package-transactions.pH8eiWbw`, qualifier4c3157e... . Old markers/evidence are never removed or rearmed.

Before disruption: verify all113 archive bytes, entire current runtime payload/metadata, current app payload with only the exact two qualified delta exceptions, actual readiness, accepted immutable files/configuration/schema, then actual noninteractive pg_dump endpoint and adequate backup space. Private app/DB/registry/code backups precede package changes. Root-private inputs cannot be read in nonprivileged review; their protected type/owner/hash validation remains a mandatory execution gate. No false claim of already verifying these private bytes is made.

Each package phase retains exact installed metadata/payload checks, original readiness, four24-second actual MP3/HLS decoded listeners with master/media/segment readiness, frequency/isolation/transitions/silence assertions, matching public now-playing, new persisted history and immutable state/schema preservation. Usage/play progress are observations, not reconstructed historical counters. No broad accepted boot/SFTP qualification is replayed.

Failure stops the job, retains initialized state and private backups/evidence, and records completed phases/last attempted and verified variants/service state. No automatic retry, data restore, old-package fallback, forceful cancellation or marker reset. Coordinator reviews exact state before recovery action; an interrupted package transaction may require separately approved recovery. A safe snapshot capsule exposes only stage, exception class and SQLSTATE; all raw diagnostics remain private.

## Fixed hashes

- Qualification: `542dd3835b020b1cd9c7adb784b9eead2d851a2c`
- Native review directory: `/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-continuation-review.7tsfe5mb`
- Bundle32251 bytes SHA256 `46b2e3eae717221ac59fe2aced4c5a05bbe144d73049d2ea1255c3144d961a0e`
- Host SHA256 `56c9ed26e1265a0948f1fd0caf05cc2f80eff8902185779c92fc8687c2940b47`
- Manifest SHA256 `3a8d754b76a9f90ba16f318abc12cfb7e335a3ede1907715383c111946fadb4b`
- New once marker: `/root/m11-corrected-package-transactions-continuation.once`

approval.NOT_ENABLED remains an inactive digest, not live authorization. No scoped-doas policy or privilege expansion is proposed.

## Complete authentication / detached launch — ONLY AFTER REVIEW AND EXPLICIT APPROVAL

One password prompt on Gatekeeper, zsh-compatible:

```zsh
doas /bin/sh -s <<'M11_REVIEWED_INITIALIZED_TRANSACTION_CONTINUATION'
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
[ -f /root/m11-corrected-package-transactions.once ]
[ -f /root/m11-corrected-package-transactions-second.once ]
[ -f /root/m11-corrected-package-transactions-third.once ]
[ ! -e /root/m11-corrected-package-transactions-continuation.once ]
source=/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-continuation-review.7tsfe5mb/host.py
work=$(mktemp -d /root/m11-package-transactions.XXXXXXXX)
install -o root -g wheel -m 0400 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = 56c9ed26e1265a0948f1fd0caf05cc2f80eff8902185779c92fc8687c2940b47 ]
/usr/sbin/daemon -f -o "$work/launcher.PRIVATE.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached reviewed initialized transaction continuation: %s\n' "$work"
M11_REVIEWED_INITIALIZED_TRANSACTION_CONTINUATION
```

The agent monitors the exact reported nonce over existing anne access to build-bsd `/repos/m11-package-transactions-<nonce>-*`. No user log copying, diagnostics or relay between chats is required. No restart/build occurs in build-bsd. No Git push.
