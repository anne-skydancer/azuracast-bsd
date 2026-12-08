# REVIEW ONLY — DO NOT RUN BEFORE SEPARATE APPROVAL

One future authentication on Gatekeeper launches the complete fixed build/updated-base/upgrade/corrected-base rollback job. This is not authorization, activation or a request to execute now. Anne reviews first. No scoped-doas policy, SSH setting or consumed earlier launcher is changed.

Final state: NEW corrected base, same source/schema as its _1 revision. No old buggy package rollback, bootstrap/fixture replay, dependency installation or jail restart. Build only build-bsd; transactions only azuracast-test. One attempt; no automatic retry/data restore. All private backups/state/evidence retained. Read README.md and all frozen executable sources before approval.

After approval only, the complete one-password block is:

```zsh
doas /bin/sh -s <<'M11_REVIEWED_PACKAGE_TRANSACTIONS'
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
[ ! -e /root/m11-corrected-package-transactions.once ]
source=/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/package-transactions-review.k9xqxpqv/host.py
work=$(mktemp -d /root/m11-package-transactions.XXXXXXXX)
install -o root -g wheel -m 0400 "$source" "$work/host.py"
[ "$(sha256 -q "$work/host.py")" = d76a1022ab9baefb959d5de176315bbf0e428be245c0810058e7c1b769fb8218 ]
/usr/sbin/daemon -f -o "$work/launcher.PRIVATE.log" /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/host.py"
printf 'Detached reviewed package transactions: %s\n' "$work"
M11_REVIEWED_PACKAGE_TRANSACTIONS
```

The agent monitors the exact reported nonce via /repos/m11-package-transactions-<nonce>-* on build-bsd using existing anne SSH. No user log copying is needed. A finished/preflight-failed result consumes the attempt; never run it again or remove the marker. Incomplete/blocked kernel I/O remains pending and is not forcibly cancelled by this job. Failure disposition is described in README.md; private database/data/registry/code backups are not automatically restored.

Review binding: release.manifest SHA256 158d0c8317256ca96bdb14bc279e7afb8cb36cf192a439a6c0c771ce3a677f97. approval.NOT_ENABLED is only that proposed digest, not a live approval. Newly built package hashes do not exist yet; they will be recorded from strict native construction and verified before each intended transaction.

New execution staging is protected: build-bsd/root and azuracast-test/var/db. The old QrVYxRYC reference is opened through pinned no-follow directory descriptors. Current fingerprints must match the accepted boot snapshot; required files cannot be silently omitted. No system modes are changed.
