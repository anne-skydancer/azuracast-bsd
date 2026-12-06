# M11 installed prerequisite evidence review — 6 December 2026

Dependency prerequisite installation is verified. This is not complete installed application or CLI bootstrap qualification.

The archive was read directly by the ordinary build account inside build-bsd: `/repos/m11-prerequisites-evidence.tar.gz`, 41,214,812 bytes, SHA-256 `5c813507b309c0c7cb1abe2f5a19a7ca592f6fd7b7520b0d55724e44369386aa`.

`evidence-review-v2/review.json` records all 14 successful checks and original text records. Both administrator batches report exit zero. The installed inventory exactly matches all 26 frozen name/version/origin identities, both archive ledgers match, all 26 staged package hashes match, and the archived pkg-static executable matches the expected SHA-256 and pkg 2.9.4. Package service handling and repository automatic updates were disabled. Command availability records agree before/after.

Every nonmeasurement process retains its PID, UID and command. Review v1 initially compared raw process files byte-for-byte; only the measuring `ps` PID changed. V2 corrects that review assumption, preserves both original snapshots and leaves all accepted application regression assertions intact. Three syslogd processes were already present before installation. Snapshot equality does not prove that no transient process existed between observations.

Original evidence remains at `/root/m11-cli-qualification.TEuPCAjS`, `/root/m11-cli-qualification.pRf216SX` and host `/root/azuracast-test-m11-host.jfIbSpA4`. Their archived root ownership and private modes were verified; original permissions were not changed. Review parsed regular archive members in memory and copied bounded text only. No archived executable was run and no privileged extraction was performed.

The host record confirms azuracast-test JID24, `/jails/azuracast-test`, VNET and independent SysV IPC, with its package repository mounted read-only. FreeBSD 15.1-RELEASE-p8/amd64 is recorded. An empty jls ip4.addr is expected with VNET; 10.8.0.101 remains administrator-reported until interface observation. Reserved ports remain 0–1023. A safe installed HTTP/TLS binding arrangement still requires qualification; no jail policy was changed.

Quiet pkg checks are represented by the batch final status; individual check statuses were not separately captured. Installed SFTPGo and its package account do not demonstrate application-managed authentication, storage isolation or bulk-transfer readiness. Actual bootstrap, service startup, TLS, boot, upgrade/rollback and mandatory SFTP qualification remain open.
