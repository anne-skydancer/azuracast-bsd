# Reported Ogg 404 fixed — 25 December 2026

The exact reported URL `https://radioskydancer.skydancerfamily.net/listen/radio_entanglements/radio.ogg` now returns HTTP 200 / `application/ogg`. An independent normal Windows GET-header request confirmed this with TLS verification result 0 and no captured audio body.

Cause: both stations' configured origins already served `/radio.ogg`, while the publishing proxies' exact audio allowlists only admitted `/radio.mp3`. The dashboard API correctly advertised Entanglements' Ogg path, but nginx rejected it before it reached the station.

The one operation `/root/radio-ogg-routing.vKBhEoxx` passed at 12:02:27 UTC. Runtime source: `c8e498072ced44d30e1915abf1cd2fff808c40bc`; apply script SHA-256 `5d2fc3ffdda9496c742a3e5dd2d67d253d1b8e869d44429198ddb16527101124`.

Exact Ogg counterparts were added to the existing MP3 locations and short aliases in these persistent files:

- `proxy-in:/usr/local/etc/nginx/conf.d/radioskydancer.conf`
- `proxy-in:/usr/local/etc/nginx/conf.d/zz-radio-stations.conf`
- `proxy-out:/usr/local/etc/nginx/radio-public.conf`

All original bytes outside the additions were preserved. Both actual nginx configurations passed native validation, then the proxies were gracefully reloaded. Their after-hashes were independently read back and matched the frozen plan.

Both stations' dashboard Ogg URLs, dedicated-domain `/listen/.../radio.ogg` routes and `/radio.ogg` aliases returned HTTP 200 with Ogg content through the private proxy and public Cloudflare endpoint, with TLS verification. The tested private Icecast administrative namespaces continued to return 404. PF was hash-verified unchanged. No engine/Icecast restart, application/database write, certificate/DNS change or library/playlist write was performed.

Working short Ogg URLs:

- `https://radio.skydancerfamily.net/radio.ogg`
- `https://entanglementsradio.skydancerfamily.net/radio.ogg`

These are routing/header checks, not a decoded playback or audio-quality qualification.

## Separate existing Skydancer setting

Skydancer's application API still advertises a custom URL ending in `/radio.mp3`, although its configured mount is `/radio.ogg`. An independent Windows GET confirmed that old custom URL still returns 404; the correct `/radio.ogg` URL returns 200. This is a separate application setting, preserved outside the approved nginx-only operation. Its correct Ogg destination is `https://radio.skydancerfamily.net/radio.ogg`.

No further administrator action is needed for the reported Entanglements routing fix. The stale Skydancer custom URL remains explicitly outstanding.
