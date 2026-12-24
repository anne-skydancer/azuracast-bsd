# Both-station certificate correction — completed

The one authenticated job `radio-cert-name-fix.Fl5PYL31` completed successfully on Gatekeeper at 04:16:09 UTC, 24 December 2026. Runtime source: `e21dc0c52c223387999fcd1b36933aeee8ec669c`.

Served leaf SHA-256: `461a3f1ff4f6a8b0b6e7270b768281164770322b623a9703ed1a00dc2e05ab2b`.

- Common Name: `radio.skydancerfamily.net`.
- Exact SANs: `radio.skydancerfamily.net`, `entanglementsradio.skydancerfamily.net`.
- Issuer: existing AMC202D Infrastructure CA.
- Valid: 24 December 2026, 04:16:03 UTC, through 24 December 2027, 04:16:03 UTC.
- CRL and issuer-download extensions restored to the existing `http://pki.skydancerfamily.net/` publication service.
- Both published CRL signatures and the new chain's full revocation checks passed before installation.
- Both stations served the new leaf and their correct APIs over private IPv4 and IPv6.
- Independent normal Windows HTTPS checks passed all four hostname/address-family combinations, HTTP 200, certificate verification result 0, with station IDs 1 and 4 online. These are TLS/API checks, not audio-start measurements.

The existing server key and station nginx configuration were hash-verified unchanged. Only the station fullchain was atomically replaced and proxy-in nginx gracefully reloaded. DNS, PF, public proxy, application data, library and playlists were not modified. The existing CA dataset was unmounted and its key unloaded before deploying the fullchain.

Separate known issue: PKI HTTPS has no configured vhost and presents the dashboard certificate, so normal validation of `https://pki.skydancerfamily.net/` fails. The actual HTTP CRL and issuer URLs work in the tested paths. This correction did not add PKI HTTPS or establish phone Wi-Fi reachability. It does not claim to resolve the separately observed browser audio-start delay.

No additional user action is required for this completed certificate correction. Root originals and the one-attempt marker remain intact. The safe root result and independent Windows checks are preserved alongside this report.
