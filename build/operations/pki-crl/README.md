# Gatekeeper CRL maintenance

`gatekeeper_crl.py` provides four actions:

- `setup --recipient ADDRESS`: audit existing scheduled hooks, perform the manual renewal, install the read-only daily check, and send a test through that check's actual native DMA mail path.
- `renew`: manual Infrastructure CRL renewal only.
- `configure-warnings --recipient ADDRESS`: change only the warning destination/checker and send a test; do not unlock or renew PKI. Existing local BSD account names, such as `anne`, are supported as well as external email addresses.
- `check`: inspect both published DER CRLs and mail a warning when either has under 30 days left, is expired, missing, invalid or future-dated.
- `test-warning`: force a clearly labelled test through the same warning path.

Renewal requires the existing native ZFS unlock and Infrastructure signing-key prompts. Neither passphrase is captured, passed as an argument, stored or logged. The utility does not read authentication credentials, create/change CA keys, or issue/reissue any certificate.

The existing offline dataset must be unused before renewal. The active Infrastructure CA's `default_crl_days` is changed to 180; `openssl ca -gencrl -config /storage/pki/infrastructure/openssl.cnf -crldays 180` generates the CRL. The new signature and exact 180-day interval are checked before DER publication by an atomic same-directory rename. The Root configuration is hashed before/after and remains untouched. Cleanup runs on normal failure, interruption, HUP and TERM, unmounting and unloading the dataset key. An unmount failure is explicitly critical; no program can guarantee cleanup after SIGKILL, power loss or a kernel failure.

After locking, the utility downloads the actual HTTP URL and verifies its bytes, signature and dates again. Full private evidence is retained under `/root/pki-crl-renewal.<nonce>/`; a safe readable receipt is exported to `/home/anne/pki-crl-renewal.<nonce>-result.json`.

The read-only checker is installed as `/usr/local/etc/periodic/daily/480.gatekeeper-crl-expiry`, called by the existing `1 3 * * * root periodic daily` system job. It never mounts or unlocks PKI storage and never signs anything. Email routing remains the existing native DMA configuration. The corrected sender checks the unique native log tag and destination queue ID, so a bounce delivered to local root cannot conceal failure to deliver the actual warning. Destination SMTP acceptance is still distinguished from inbox receipt. The test Message-ID is exported for an independent recipient-mailbox check.

The pre-install audit covers system/user cron and periodic hooks plus referenced local scripts. Matches are reported by file, line and CRL-related term; arbitrary cron arguments and possible credentials are never exported. No automatic signing job is installed. Renewal remains attended.

Configuration evidence includes the active CA section, default server extension section and exact relevant CRL/AIA lines. Normal default issuance can be confirmed from those lines; an explicit `-extensions` or `-extfile` can override OpenSSL defaults. The separate radio-certificate operation's explicit profile now contains the same CRL and issuer URLs.

Focused unprivileged native regressions cover real disposable-CA CRL generation, 180-day validity, corrupt-signature rejection, exact 30-day warning boundaries for both CRLs, missing-file warnings, atomic DER publication, storage-cleanup failure reporting, and the demonstrated remote-rejection/local-bounce pattern. No real CA, installed service or mailbox is touched by those fixtures.
