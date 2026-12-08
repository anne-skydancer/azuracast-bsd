# Actual certificate CLI contract

Frozen production vendor is not classmap-authoritative; its original classmap
does not list CertificateImport, but the exact CLI PSR-4 prefix resolves it.
Autoloading is not the certificate import failure.

The original CLI builds an Environment without registering its static instance.
Certificate control reaches Acme::getAcmeDirectory(), whose static accessor
throws TypeError. The old exact CLI exits 1 even before nonexistent certificate
input can be read. The minimal certificate-branch setter is required.

The final exact a9d4 CLI (de361d27...) passes full entry-point tests using UID1001,
the existing native daemon launcher and generated fixture certificates. It starts
only its isolated nginx on a dynamically assigned loopback TLS port, imports via
the actual Runtime HUP and repeated TLS leaf observation, rolls back via the same
CLI, rejects a wrong SAN without changing the old leaf, and cleans up to stopped.
The nginx owner/master/generation/attempts stay unchanged across import. Static
error capsules omit fixture credentials, PEM data and private fixture paths.

Application source is a9d4ebd946eb41c6ea5dbb6f045ada8b1502be70. Backend diff from
4cd contains only backend/bin/azuractl; frontend/translations/engine/dependency
locks remain unchanged. Assembly of one updated application archive is necessary
for this source repair. The root component reuses the already verified 4cd
engine archive 4c9cf63d... unchanged: no engine build or normalization. Old package
rollback records, baselines, library and playlists are preserved. Construction
and actual installation remain pending the coordinated administrator job.
