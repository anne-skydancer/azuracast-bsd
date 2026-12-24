# Radio certificate and PKI findings — 24 December 2026

Status: investigation and focused correction preparation complete; live certificate replacement not executed.

## Verified live behavior

- The Infrastructure CA certificate advertises `http://pki.skydancerfamily.net/root.crl` and the root issuer certificate at the same HTTP origin.
- The existing dashboard certificate advertises `http://pki.skydancerfamily.net/infrastructure.crl` and `infrastructure.crt`.
- Both internal resolvers return the existing `pki` → `proxy-in` CNAME, with `10.8.0.80` and `fdc1:5d5b:ed9d:2100::80`.
- From Anne's workstation, the actual root CRL URL returned HTTP 200 over IPv6 in 0.014892 seconds. Its SHA-256 exactly matches `/storage/pki-public/root.crl`.
- From Gatekeeper, both CRLs and both issuer certificate downloads returned HTTP 200 and exactly matched their published files. OpenSSL verified both CRL signatures and the existing dashboard chain with `-crl_check_all`.
- Root CRL: next update 2 December 2027, 03:22:12 UTC. Infrastructure CRL: next update 1 January 2027, 03:23:50 UTC. The latter requires renewal before that date; this investigation does not establish a renewal schedule.
- `https://pki.skydancerfamily.net/root.crl` fails ordinary Windows TLS validation with `SEC_E_WRONG_PRINCIPAL`. The PKI vhost only listens on HTTP. HTTPS falls through to the dashboard certificate, whose only SAN is `radioskydancer.skydancerfamily.net`.
- Public resolver 1.1.1.1 returns NOERROR with no A answer for `pki.skydancerfamily.net`. Publication is currently internal; external availability is not established.

The HTTP CRL publication service is working from the tested wired workstation and Gatekeeper paths. HTTPS PKI routing is absent. Neither result establishes the phone's Wi-Fi path: that path was not available for a direct observation. The existing loaded PF evidence includes UDM transit-to-LAN isolation; it must not be represented as a demonstrated phone drop without matching traffic evidence.

## Defects in the newly issued station certificate

The deployed station leaf has the invented Common Name `radio-stations.skydancerfamily.net`. Its SANs already contain the actual two station names, but its profile omitted both CRL distribution and issuer-download extensions. Those omissions differ from the existing dashboard certificate's established PKI profile.

The focused correction uses the existing key and AMC202D Infrastructure CA:

- Common Name: `radio.skydancerfamily.net`.
- Exact SANs: `radio.skydancerfamily.net` and `entanglementsradio.skydancerfamily.net`.
- CRL: `http://pki.skydancerfamily.net/infrastructure.crl`.
- Issuer: `http://pki.skydancerfamily.net/infrastructure.crt`.

An owned disposable native OpenSSL CA signed the exact corrected profile successfully. Both hostname verifications, the reused-key check, and the extension assertions passed. The proof also exercised the production correction's public-CRL download/verification function against the actual publication service.

## Replacement boundary

The attended, one-attempt correction requires administrator authentication and the existing encrypted CA's native passwords. It verifies published CRLs and the new chain before atomically replacing only the current station fullchain. It retains the private key, reloads proxy-in nginx, verifies the served new leaf and both station APIs over IPv4 and IPv6, and restores the previous fullchain on a post-install failure where safe. It returns the CA dataset to its original offline state.

It does not add a PKI HTTPS vhost, change trust policy, alter DNS/PF/public routing, touch application data, or claim to fix a separate browser audio-start delay. Changing the certificate Common Name alone is not proof that the phone's HSTS error is resolved.
