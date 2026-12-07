# Construction repair — complete inactive review receipt

Both demonstrated packaging defects are repaired: strict deterministic numeric 0/0 normalization with preserved staged modes/payload/manifests, and supported pre-install/pre-deinstall/post-install hooks with upgrade-stop failure propagation. The final compressed bytes are decompressed and verified, including native reader hook preservation, before atomic publication. Failed normalization leaves the original artifact intact.

- Application revision: `dae587a367e56479aba2202de0fb7312b9dd08ab` (source/vendor/frontend/notices unchanged).
- Corrected packaging/qualification revision: `7c2cded44555539b2462b30d75f589bec51bac6f`; builder/helper hashes are in RELEASE-HASHES.json and frozen inputs.json. The stale application-source builder is not executed.
- New Gatekeeper bundle: `/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/installed-acceptance.tovt3lm5/acceptance.tar.gz`.
- Bundle SHA-256: `1e6b91bd4ef1398894ec394943b6c297ce7ee74b1582ede2a18dae739ad2e777`.
- New external root batch SHA-256: `2812b7fcb724098095656bcd1eb8de39ab12dd09962112798a1026781a9eef00`.
- Release manifest SHA-256: `a3b820078082819d25c78bcc668c5862c25595e4bdd7a6512aaa76bcce81e9a5`.
- Review-only administrator rearm script SHA-256: `f8231e8ceadfadabdc59c92ac7cadcc25a5aa1c4340790a5f448e73714c51caa`.

A new reviewed root batch is required only for the helper allowlist; actions/targets/privilege scope remain unchanged. The constructor and isolated-mode builder bind the corrected external tools. Current build-bsd pkg is 2.9.2; the same writer convention was verified in tagged 2.9.2/2.9.4 source. No package tool upgrade was made.

Focused evidence: 38 inert archive/codec cases, supported hook behavior, real native reader parsing and the actual Python -I stage-only loader/hash-refusal controls pass. Malformed owners/modes/paths/PAX/links/sparse data/manifests/hooks/bytes and codec/reader failures are rejected without publishing a replacement. No unrelated accepted engineering qualification was repeated. No actual candidate package construction or privileged operation ran for this repair.

The prior failed attempt remains consumed. Root evidence `/root/m11-installed-acceptance.soFpYzei` and protected build staging `/var/tmp/m11-installed-build.ltt7ag0Y` remain untouched. Curated prior archive SHA-256 is ef425564bcf4ff704711d80541f8ed4c93c50c8944e11ed60948d83cc8cbfd7e. Runtime2 closure/backport qualification remains valid; installed acceptance has NOT passed.

## Next actor and exact boundary

The coordinating chat independently reviews this complete shared package, planned hooks, evidence and `authorization/rearm-reviewed.sh` first. Anne needs no action now and must not relay messages. After review and explicit administrator approval, `authorization/REARM-ON-GATEKEEPER.txt` contains the single complete authenticated action. It preserves old consumed state/approval, retains launch.lock, keeps doas rules/entry/runner unchanged, and renews only this pinned release without submitting it. Failure disables the new approval and requires review. It has NOT been executed.

Only after that renewal and execution authorization may the agent use the unchanged fixed start operation once, then monitor read-only status and collect the consolidated evidence. The justified next privileged run is one corrected complete acceptance attempt, not a separate construction-only precheck. No reset/rearm/retry, installation, service/jail action, production access, privilege expansion or Git push occurred here.
