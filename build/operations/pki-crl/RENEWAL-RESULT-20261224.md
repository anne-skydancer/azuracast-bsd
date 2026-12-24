# Infrastructure CRL renewed; external warning delivery blocked

Executed utility: authoritative revision `57d19347b9e05cd6cce79b305c1c506633d73c3c`, SHA-256 `4e7bf2234b9f4f2c407a6166b6b18b7e02169a14372d7bf100a692d3a135f9a6`.
Root evidence: `/root/pki-crl-renewal.ltyioe59`; readable original receipt: `/home/anne/pki-crl-renewal.ltyioe59-result.json`.

## Completed

1. Standard system/user cron and periodic hooks, including referenced job scripts, were inspected. No scheduled CRL renewal was found. PKI references in the trust bundle, rc.conf and PF do not constitute renewal jobs. No automated signing job was added.
2. The administrator ran the staged utility. It unlocked existing storage, used `/storage/pki/infrastructure/openssl.cnf` for `openssl ca -gencrl -crldays 180`, verified the resulting signature and exact interval, and published DER atomically.
3. The active Infrastructure config now has `default_crl_days = 180` at line 22. The Root config hash was unchanged. No CA key or server certificate was changed.
4. The CRL was downloaded from `http://pki.skydancerfamily.net/infrastructure.crl` and verified by the native job. An independent Windows download matched its exact SHA-256 and was parsed again using native OpenSSL.
5. A daily read-only check is installed at `/usr/local/etc/periodic/daily/480.gatekeeper-crl-expiry`, under the existing `1 3 * * * root periodic daily` schedule. It examines both published CRLs, with a strict under-30-day warning boundary, and also warns on expiration/missing/invalid data. It requires no CA password.
6. The actual config selects `server_cert` at line 28. Its CRL URL is present at line 56; issuer URL at line 57. This verifies the default server issuance profile; callers can still override OpenSSL defaults with an explicit extension file. The corrected radio issuer's explicit profile includes the same URLs.

## Actual downloaded CRL and lock status

```
lastUpdate=Dec 24 06:13:05 2026 GMT
nextUpdate=Jun 22 06:13:05 2027 GMT
crlNumber=0x1001
sha256=71b3969eebf82a253ca03aaf9d4522697822a9cbd6a1026dcffbfd16345c4b66

gatekeeper/storage/pki:
mounted=no
keystatus=unavailable
```

## Remaining blocker: actual warning delivery

The requested test warning was submitted through the installed daily check's native DMA path. Microsoft rejected direct delivery from Gatekeeper's public IP with `550 5.7.1 ... blocked using Spamhaus`. The mailer returned zero after bouncing the message to local root. The connected recipient Outlook mailbox contains no matching test message. Thus the original receipt's `status=passed` and `warning_sent=true` are **not** evidence that the recipient received it; external delivery failed.

The expiry check is scheduled, but external warnings cannot be considered working until an approved working mail relay is provided. No relay, mail credentials or host mail routing has been changed. Anne has been asked for the approved relay and existing protected credential-file path; no password should be pasted in chat.

A narrow source repair now distinguishes the actual destination queue's SMTP result from a successfully delivered local bounce. Its exact source SHA-256 is `22c74637425ba39e3da656989e947e8d1fda3cf50c94f81be22094caa7199b44`; the native focused regression passes the observed rejection pattern. This correction is prepared and tested, **not installed**. The currently installed utility remains the executed SHA-256 above. The next administrative handoff must be notification-only: install the corrected checker and approved mail route, then send and verify one test. No CA unlock or CRL regeneration is needed.

For subsequent manual renewal, the installed maintenance command is:

```sh
doas /usr/local/bin/python3.12 -I /usr/local/sbin/gatekeeper-crl renew
```

Do not run it again to troubleshoot email delivery.
