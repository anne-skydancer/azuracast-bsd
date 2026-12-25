# Ogg publication repair — 25 December 2026

Both actual station origins return HTTP 200 / `application/ogg` for their configured `/radio.ogg` mount. The dashboard API advertises that path for Radio Entanglements. The persistent dashboard/private/public proxy configurations only allow exact MP3 publication locations, so `/listen/radio_entanglements/radio.ogg` is rejected before reaching the station.

`prepare.py` adds an exact Ogg counterpart beside every existing exact `radio.mp3` audio location, including existing short aliases and HTTP redirects. Each new block preserves the existing upstream TLS, audio settings and restrictions, changing only `radio.mp3` to `radio.ogg`. It proves that removing its additions recovers the original bytes. It does not expose a broader station or Icecast namespace.

`apply.py` accepts only three fixed nginx configuration targets, verifies their reviewed before/after hashes, retains backups, replaces them atomically, tests both real jail nginx configurations, and gracefully reloads only those two proxies. It verifies private Ogg response headers and private denied Icecast paths, then separately reports public Cloudflare response headers. A local configuration/reachability failure restores the original configs where safe; a public-only network/cache failure is reported separately without discarding the validated local correction.

The operation does not write the application, database, library, playlists, engine configuration, certificates, DNS or PF. It does not restart the engine or Icecast. Stream probes inspect HTTP headers and close without saving audio; they do not establish decoded audio/playback quality.

Station and dashboard nginx includes remain in their normal persistent files. The existing MP3 locations and every byte outside the added Ogg blocks are preserved. MP3 may legitimately return 404 from an origin that now publishes only Ogg; this change does not invent an MP3 encoder or disguise Ogg as MP3.

Separate observed application setting: Skydancer's public API still advertises a custom URL ending in `/radio.mp3` while its actual mount is `/radio.ogg`. This proxy operation adds the correct `/radio.ogg` alias but does not silently change that application setting.
