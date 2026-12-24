# Open radio incident — previous completion limited to routing

The requested user outcome is **not resolved**. The private DNS/nginx batch
passed its server-side checks, but that did not establish prompt browser
playback or ordinary-phone certificate trust. Preserve its exact evidence;
do not transfer that success to the unresolved client outcomes.

## Verified findings

* The private certificate contains radio.skydancerfamily.net and
  entanglementsradio.skydancerfamily.net. Strict Windows trust validates both
  names because the Windows installation trusts the private AMC202D CA.
* A separate public-CA-only trust bundle rejects the private route for BOTH
  names: error20, unable to get local issuer certificate. The same bundle
  validates the existing Cloudflare path for BOTH names (Google Trust Services
  WE1). Adding a URL path to a certificate is not a TLS operation; adding SANs
  alone cannot supply public trust for a private issuer.
* The phone's Wi-Fi HSTS block is user-reported. Its exact address/code was not
  captured, and the user declined further phone troubleshooting at3am. Do not
  claim independently verified phone trust-store contents or a completed fix.
* Independently reproduced AFTER the routing repair using installed
  Edg/159.0.4402.78 and the actual unmodified station page:
  private IPv6 proxy, HTTP200, valid TLS, native audio readyState0/currentTime0
  for about50seconds. Native pipeline reached kPlaying at
  **50.776s** after media creation, then currentTime advanced.
  The disposable profile had no personal extensions or settings, and was
  removed. No player workaround or browser security/autoplay flags were used.
* The user browser's earlier short attempt was destroyed after1.871s; that
  alone did not establish why it stopped. The isolated full attempt remained
  loaded and reproduced the initialization delay without an application stop.

The matching vendor regression is documented in
[MicrosoftEdge/WebView2Feedback5858](https://github.com/MicrosoftEdge/WebView2Feedback/issues/5858).
Reports include .78. Microsoft's
[security release notes](https://learn.microsoft.com/en-us/deployedge/microsoft-edge-relnotes-security)
identify .78 as the21December2026 Stable release. No corrected release was
verified. This does not independently explain every phone Wi-Fi/mobile-data
difference. Do not substitute a desktop diagnosis for missing phone evidence.

## Exact access blocker

The existing anne SSH account cannot read protected origin certificate/key
directories or change live DNS/TLS without administrator authentication.
`doas -n` returned `Authorization required`. No permissions, doas policy,
trust store, HSTS setting, application, package, media or playlist was changed
after the mobile TLS report. No new CA/client/account/renewal service was added.

## One complete recovery candidate — NOT EXECUTED

Source revision: `22d45b687c0632b906537bbf541dbe2ecd93dce8`.

This proposal restores ONLY the two station DNS aliases to their original
public Cloudflare path, where public certificate trust is already verified.
It is **regression containment**, not completion of private publication or the
Windows MP3 startup repair. A durable private listener route still needs an
appropriate publicly trusted certificate before being advertised to ordinary
phones. No private CA installation or certificate warning bypass is proposed.

The candidate validates the original immutable root result and DNS helper,
changes only owned target RRsets using native PowerDNS commands, rectifies,
increments SOA, notifies the existing secondary and purges targeted caches.
It checks stored aliases on both servers, recursive answers on both servers,
and both public station APIs using ONLY bundled public CA roots. Existing
cached private answers may persist for up to300seconds. It retains the private
TLS endpoint during that interval and preserves all previous evidence/markers.
Concurrent foreign target changes fail closed. No PKI unlock, proxy/PF write,
Icecast exposure, station restart, package or library operation is performed.

If the recovery is reviewed and chosen, its complete one-command activation
from an existing Gatekeeper terminal is:

```sh
doas /bin/sh /home/anne/recover-radio-public-tls.sh
```

It needs one normal doas authentication, detaches, and exports safe root-owned
JSON progress for direct monitoring under
`/home/anne/radio-internal-radio-tls-recovery.<nonce>-NNN.json`.
No phone test commands or log courier are needed. Do not execute it as if it
were the final private-certificate fix. No activation is requested tonight.

Bindings:

* Launcher: `b6a301317e6862c0e4517c2ce102de4f133b66e95c94491799aaed19c7454b80`
* Helper: `d2125402390294fb9781b919ea522020d91111bcda36fcd22b21876b817a6a9c`
* Public trust bundle: `15783a17671365196e5e4ba6ddea3132df72538fef70be91bbd91f45c85c170f`
* Original frozen DNS module: `20ff89a536192dd7b09839ef244a7f557b416f7cd9856eca3989417774ad2e16`
* Original completed receipt: `bd44908ba2c2b1538e0227c7478540c220aaf839246880619e63de8435e1ec8b`

Prepared files are under Gatekeeper `/home/anne/radio-mobile-tls-recovery/`,
with launcher `/home/anne/recover-radio-public-tls.sh`. They were byte-verified
and shell/Python syntax checked, not privileged-run qualified. The native DNS
mutation mechanism itself is unchanged from the earlier focused tests.

Raw evidence: `after-routing-edge-native.json`, `PUBLIC-TRUST-COMPARISON.json`,
`current-certificate-coverage.json`. The exact browser diagnostic source is
archived for provenance; it ran from the original workspace work/ directory.
