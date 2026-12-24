# CRL maintenance complete — local BSD warning delivery verified

Anne selected the existing local BSD account `anne` instead of external Outlook delivery. The notification-only operation `/root/pki-crl-notify.osxxy99a` passed at 06:25:59 UTC on 24 December 2026.

- Installed utility source: `8c2e577eca82ae458a4a2686acc9867b28f7653d`.
- Installed utility SHA-256: `58039b675efacbcfcedcfdde8f11f4b91c1c8afe326a48a9c7e7dd7a320a8882`.
- Persistent recipient: `anne` in `/usr/local/etc/gatekeeper-crl-monitor.json`.
- Existing daily job: `/usr/local/etc/periodic/daily/480.gatekeeper-crl-expiry`, under `1 3 * * * root periodic daily`.
- The checker reads both published CRLs, warns when either has under 30 days left or is invalid/unavailable, and does not unlock/sign with the CA.
- The updated checker verifies the exact native destination queue's result, distinguishing successful local delivery from a rejected external message bounced to root.

The requested test message was delivered to `/var/mail/anne`. Independent read-only inspection found exactly one matching Message-ID, subject `TEST: Gatekeeper CRL expiry`, recipient `anne`, and the current CRL dates. Its Message-ID is `<179809355942.72629.3161060767648260940@gatekeeper.skydancerfamily.net>`. The verification did not change the message or its read state.

This operation did not unlock PKI, generate another CRL, change any CA key/certificate, or modify global mail routing. Its before/after states were both `mounted=no`, `keystatus=unavailable`. The Infrastructure CRL's exact SHA-256 remained `71b3969eebf82a253ca03aaf9d4522697822a9cbd6a1026dcffbfd16345c4b66`.

The completed renewal remains:

```
URL: http://pki.skydancerfamily.net/infrastructure.crl
lastUpdate=Dec 24 06:13:05 2026 GMT
nextUpdate=Jun 22 06:13:05 2027 GMT
```

The active Infrastructure `default_crl_days = 180` is preserved, the Root configuration is unchanged, and default `server_cert` issuance includes the actual CRL URI as previously verified. No automatic renewal job exists; attended renewal remains required. The expiry checker is automatic and its selected delivery path is now demonstrated working.

The earlier Outlook rejection evidence remains preserved. That external route is not used for these warnings. The local-delivery result supersedes the earlier outstanding warning-delivery blocker. No SMTP relay credentials or further administrator action are needed for this task.

Anne can read the message using the normal `mail` command on Gatekeeper. No immediate user action is required.
