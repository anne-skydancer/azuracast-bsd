# Internal radio DNS / nginx / TLS — completed

Job: `/root/radio-internal-launch.CYCsbMxc`. Result **passed**, completed
2026-12-24T02:51:56Z. Exact deployed routing source:
`b67ef872075c021222a910a8386f355155c53155`. Root batch SHA-256
`20ff89a536192dd7b09839ef244a7f557b416f7cd9856eca3989417774ad2e16`;
inputs SHA-256 `e63d8f6a7a11cc7960d592fcffbdb3692d7ffb4811144a1aac535b5eb2b8ae64`.

## Persistent result

Both radio.skydancerfamily.net and entanglementsradio.skydancerfamily.net now
have A 10.8.0.80 and AAAA fdc1:5d5b:ed9d:2100::80, TTL300, in the stored
PowerDNS zone on **both** servers. Recursive answers from 10.8.0.53 and
10.8.0.54 passed. The previous internal CNAMEs to the public apex were replaced.
Existing secondary notification, SOA increment and DNSSEC mechanisms were used.

Private nginx configuration is saved at
`proxy-in:/usr/local/etc/nginx/conf.d/zz-radio-stations.conf`, SHA-256
`1303de65c8612602ac2438d2d3063be45cc9a934277f1d196f1b28a4d2e7ef07`. The enabled native startup
configuration includes this file; complete nginx validation and a graceful
reload succeeded. The existing public station path mappings were retained,
with private listeners and verified backend TLS. No reboot was performed.

The new two-name certificate is issued by the existing Infrastructure CA,
SHA-256 `d3834365368767be6114ebfd51085e8808f240be3560d044e9439ab016869a37`.

```text
subject=C=PT, O=AMC202D, CN=radio-stations.skydancerfamily.net
issuer=C=PT, O=AMC202D, CN=AMC202D Infrastructure CA
notBefore=Dec 24 02:48:39 2026 GMT
notAfter=Dec 24 02:48:39 2027 GMT
X509v3 Subject Alternative Name: 
    DNS:radio.skydancerfamily.net, DNS:entanglementsradio.skydancerfamily.net
```

The encrypted CA dataset was returned to mounted=no, keystatus=unavailable,
canmount=noauto. Its normal issuance database advanced; it was not rewound.
CA keys were not exported. The new leaf key is root-protected on proxy-in.

## Actual listener results

All captures used verified HTTPS. The installed native FFmpeg decoded each
capture to eight seconds of nonzero PCM. Public checks traversed Cloudflare
from Gatekeeper; this is not a physical mobile/external-network vantage point.

| Listener | HTTP | Decoded seconds | PCM peak | TLS verified |
| --- | --- | --- | --- | --- |
| private-radio.skydancerfamily.net-mp3 | 200 | 8.0 | 19926 | True |
| private-radio.skydancerfamily.net-hls | 200 | 8.0 | 20331 | True |
| public-radio.skydancerfamily.net-mp3 | 200 | 8.0 | 19936 | True |
| public-radio.skydancerfamily.net-hls | 200 | 8.0 | 20502 | True |
| private-entanglementsradio.skydancerfamily.net-mp3 | 200 | 8.0 | 3648 | True |
| private-entanglementsradio.skydancerfamily.net-hls | 200 | 8.0 | 23400 | True |
| public-entanglementsradio.skydancerfamily.net-mp3 | 200 | 8.0 | 3645 | True |
| public-entanglementsradio.skydancerfamily.net-hls | 200 | 8.0 | 3753 | True |

Both private IPv4/IPv6 station APIs matched the expected station IDs 1 and4.
Icecast administrative namespaces returned404 on private and public hosts;
direct DMZ connections to Icecast ports8000 and8010 remained denied. Public
nginx and PF file hashes passed unchanged. No PF/UDM policy was broadened.

## Windows and scope limits

Normal Windows DNS resolves both names to the private IPv4/IPv6 addresses.
Normal Windows certificate validation passed for both. Station pages, correct
online station APIs, MP3 and HLS master playlists all returned200 through
10.8.0.80. MP3 first-body times were
0.2913s
and 0.2668s.
These are network delivery measurements, **not** Edge play-to-sound timing.

The existing Edge station page loaded without a certificate interstitial and
showed live song metadata. User activity interrupted the attempted automated
Play click; subsequent observation showed Stop. This does not establish an
independently timed acoustic startup result. No player workaround or browser
setting was changed. A separate Windows media-status script was blocked by
the existing execution policy; that policy was not bypassed or changed.

Clients using the isolated UDM Wi-Fi resolver or public/secure DNS remain on
their existing policy/path. This operation qualifies trusted LAN clients using
ns1/ns2. It does not claim that isolated Wi-Fi private routing or the previously
observed Edge MP3 parsing delay is repaired.

No application code, application database, media files or playlists were
modified by this operation. Existing broadcasting/history/listener activity
continued. No reinstall, bootstrap, package construction or engine update ran.
No catalogue fingerprint/count investigation was repeated.

## Credential stall and source repair

The initial spawned SSH window was not visible to the user. Its prepared
credential phase was resumed from the attended Gatekeeper terminal, preserving
the original frozen job, input hashes and marker. No routing phase was replayed.

The apparent second stall was a wrapper defect: it forwarded native stderr
but hid native stdout. ZFS writes its unlock prompt to stdout. Entering the
PKI passphrase in the existing terminal allowed this same job to complete.
The separate source fix forwards both native output streams; it was committed
as174e8926f0c00bd88d1fe8249fe0050a9e6a39ea and passed an owned disposable
pseudoterminal test proving both prompts visible and the dummy token absent
from terminal output and logs. That fix was byte-mirrored to Windows. The
completed root job still used its original hash-bound routing implementation.

Reference for native prompt destination:
[OpenZFS2.4.2 libzfs_getpassphrase](https://raw.githubusercontent.com/openzfs/zfs/zfs-2.4.2/lib/libzfs/libzfs_crypto.c),
lines288–295. No key material or real credential was used in the fixture.

## Evidence

`ROOT-FINAL-ORIGINAL.json` is the byte-exact exported root result, SHA-256
`bd44908ba2c2b1538e0227c7478540c220aaf839246880619e63de8435e1ec8b`.
`ROOT-RECEIPT-VERIFICATION.json` records its export path/hash.
`WINDOWS-NORMAL-DNS-TLS.json` records independent Windows results.
`status-history.json` retains numbered safe progress exports. Private command
logs, listener captures and the new leaf-key copy remain in the root evidence
directory. Both original and credential-continuation markers remain intact.

No further administrator action is required. No Git push was performed.
