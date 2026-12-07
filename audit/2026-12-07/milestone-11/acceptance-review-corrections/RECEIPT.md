# M11 inactive acceptance review corrections

1. The installed jail probe now invokes only `/bin/freebsd-version -u`. No kernel-image inspection is requested inside the jail.
2. The offline installer forcibly adds every exact SHA-256-reviewed archive, including packages whose name/version already match. PostgreSQL 18.7 from the baseline LLVM build therefore cannot be retained merely because its version equals runtime2. After installation, every selected name/version is required, the selection must contain all 111 packages, and `pkg check -s` checks their complete installed payload set instead of only the three application packages.

Application revision remains dae587a367e56479aba2202de0fb7312b9dd08ab. Only qualification scripts/documentation change. The external host batch, scoped launcher/runner and two doas rules remain unchanged. The new bundle and three-line manifest bind the corrected contained installer/driver to a new fixed source path. approval.NOT_ENABLED is regenerated; no live approval exists.

Targeted checks: shell syntax; Python compilation and exact userland-only probe argv; mocked same-version control forces all 111 archive adds and checks all 111 payloads; bad archive, missing selected package and failed payload verification refuse success. These are control-flow tests, not actual installed package qualification. No completed application/broadcast/storage/lifecycle engineering checks were repeated. No construction, installation, doas activation or jail operation occurred. The previous frozen review remains preserved as superseded inactive evidence.
