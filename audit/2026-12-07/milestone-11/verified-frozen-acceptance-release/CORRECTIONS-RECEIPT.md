# Final M11 verified acceptance review receipt

- Jail version command: `/bin/freebsd-version -u`; no kernel-image probe.
- Reuse now requires matching frozen build metadata (including LLVM options, dependencies and the complete file/checksum manifest) AND a successful actual installed payload checksum check. Missing or differing packages are replaced from their exact reviewed SHA-256-bound archives. Replacements must verify successfully; the full selected 111-package set is checked afterward. `package-verification.tsv` records retention/replacement and its reason.
- Application revision unchanged: `dae587a367e56479aba2202de0fb7312b9dd08ab`.
- Qualification commit: `d36064371bb7bf1ac1ca1c391c2b3c65918f5496`.
- Frozen Gatekeeper bundle path: `/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/installed-acceptance.zq7f5l06/acceptance.tar.gz`.
- Bundle SHA-256: `d5656141379ef33314387f3453fc94d3ee15ee9a0a5ba8d389b8a9e24779f6a6`.
- External host-batch SHA-256: `a989e6605a18efa7c285910442b4d0c2a8befe9f8bd3ae5ee2e084d60fe5b9bd`.
- Release manifest SHA-256: `961539eb86f87614b71f710b61772bb991bab7f4a5070e3bf71cefe2a0826e37`.
- Regenerated `approval.NOT_ENABLED` contains the new manifest digest; no live approval token exists.

This supersedes inactive review bundle `4aade5501289062e9a3e2f543f5bdb25bd87264ca931f236367c565a2f82044b`. Earlier artifacts remain preserved. Only targeted metadata/payload retention and repair controls, the userland-only probe argv, and the native read-only archive metadata query were checked. No unrelated completed engineering checks were repeated. The complete newly frozen archive inventory and checksums were verified as data. No doas activation, construction, package installation, service operation, jail restart or Git push occurred.

Next actor: Anne reviews this complete package. No administrator action or activation is requested now. After final approval, the one complete administrator activation handoff will stage the reviewed scoped launcher; Jackie will then submit and monitor its single acceptance attempt through existing Anne SSH access.
