# Corrected M11 frozen review receipt

- Jail version command: `/bin/freebsd-version -u`; no kernel-image probe.
- Installer: forcibly adds all 111 exact reviewed SHA-256-bound archives, even for matching installed name/version. Checks every selected identity and all 111 installed payloads afterward with `pkg check -s`. The baseline PostgreSQL 18.7 LLVM build cannot be retained on a version-only decision.
- Application revision unchanged: `dae587a367e56479aba2202de0fb7312b9dd08ab`.
- Qualification correction commit: `ab59c322d5a17af5119697cb401e7b4efc0574cd`.
- New frozen bundle SHA-256: `4aade5501289062e9a3e2f543f5bdb25bd87264ca931f236367c565a2f82044b`.
- External host-batch SHA-256 (unchanged): `654f167f370d0a252b834b9b9161c49825750e72207f1dca7681d90ddcc3d34e`.
- New three-line release manifest SHA-256: `c7fc3ad9353298f5c3e6f4143ea1fe0448a345a935e3c74298a65bdd6cdf9416`.
- `approval.NOT_ENABLED` contains that new manifest digest; no live approval token exists.

This supersedes the earlier inactive review bundle `417903c7a25c54084d38cc26a3d12a473fe5b240f5b7444b0d8d046d52ac5134`. Earlier evidence and artifacts remain intact. Only the two corrections received targeted checks (syntax/argv and mocked package-control-flow success/refusal cases); completed engineering qualifications were not repeated. The complete newly frozen archive inventory and checksums were verified as data. No doas activation, construction, installation, service operation, jail restart or Git push occurred.
