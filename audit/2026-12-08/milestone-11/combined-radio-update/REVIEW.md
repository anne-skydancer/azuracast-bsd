# Combined native TLS and radio publication update — 8 December 2026

Scope: one reviewed administrator action for the existing azuracast-bsd installation. No package construction/reinstallation, bootstrap replay, schema migration, jail restart, music import/scan or production data reset. The accepted M1–M10/M11 evidence stays immutable.

## Custom certificate import

Native CLI adds `azuractl certificate-import --certificate /absolute/fullchain.pem --private-key /absolute/key.pem --json` and `azuractl certificate-rollback --json`. Both run as the existing unprivileged application identity. No web upload endpoint or PHP root permission is introduced; this implements the upstream custom-file method in native form.

PEM chain/key matching, validity dates, SAN hostname coverage, server EKU, chain signatures/order, size, regular-file input and private-key permissions are checked. Generation directories and key/combined PEM are owner-only. One atomic generation pointer selects the certificate/key pair; the combined Icecast-compatible PEM is maintained without restarting audio services. Nginx configuration is checked through the existing typed lifecycle, HUP is sent to its validated process owner, and fresh literal-loopback TLS connections must present the expected leaf three times. Failure restores/reloads the prior certificate. The previous generation is retained; ordinary successful operation retains two generations. Unexpected entries are preserved and reported as cleanup pending. ACME issuance and native bootstrap use the same nonblocking certificate lock, and ACME cannot replace an explicitly imported custom certificate.

Actual unprivileged FreeBSD nginx/OpenSSL fixture passed: import and live leaf change, private modes, expired/mismatched/malformed/foreign-host/oversized/bad-chain input denial without mutation, activation failure restoration, concurrent import rejection, bounded generations, explicit rollback, symlink/unsafe-key rejection, forced-ACME exclusion, and native bootstrap validation of imported material. Exact final fixture evidence: /home/anne/.cache/azuracast-qualification/application/milestone11/certificate-import.bzsvaoum.

PHP8.5.13, nginx1.30.8, OpenSSL3.5.9. Only disposable generated keys and an anne-owned test nginx process were used; all own fixture processes were stopped. Production certificate/key files have not been opened as anne or changed.

## Existing certificate selection and trust

Recovered from Gatekeeper's original continuity transcript: `/storage/proxy-out/tls/origin.crt` and `.key`, root-owned protected source pair. The existing public listener independently presents the same wildcard Cloudflare Origin certificate (DER SHA256 `6b0c224f9b5214c6a8670728750b14fab062f65340d3e2a22b0565fb04671611`, public-key PEM SHA256 `b7f0a299bb5dd70e24a2486d0bca425f6595057592336ca53dd4bbc4fe3cec58`). It covers the apex and one-level wildcard and expires29November2041. Root batch rechecks the exact leaf and matching private key before import; private key bytes stay on Gatekeeper, never enter Git/frozen review inputs or readable receipts.

Import intentionally gives the application service UID an owner-only copy of this existing wildcard key. That shares its certificate identity with proxy-out; the already-documented shared-UID limitation applies. Original source pair permissions and contents remain unchanged. No CA signing key, PKI configuration, global trust store or Cloudflare setting is accessed/changed. Public Cloudflare Origin RSA trust anchor is included ONLY in the reviewed proxy-out upstream trust file, alongside the old private origin certificate for transition/rollback. Its actual signature/name verification against the existing origin leaf passed.

Cloudflare Origin certificates are origin certificates, not browser-trusted direct-IP certificates. Public clients use the existing Cloudflare HTTPS edge. A private-IP browser warning is not claimed repaired by a wildcard DNS certificate.

## Correct public routing and isolation

Dashboard: `https://radioskydancer.skydancerfamily.net/` -> verified AzuraCast HTTPS9443.
Station: `https://radio.skydancerfamily.net/` -> `/public/radio_skydancer` on the same AzuraCast HTTPS backend, including application static/API routes.
Stream: `/radio.mp3` on the station hostname -> existing application web proxy `/listen/radio_skydancer/radio.mp3`, not directly to Icecast. The exact existing listen mount and enabled HLS output are allowed; remaining `/listen/` and legacy `/radio/` namespaces and Icecast admin/status paths are denied. Source methods are denied on public audio locations. CORS is public-listener-only.

The only new PF allowance is proxy-out172.31.253.10 -> AzuraCast10.8.0.200 TCP9443. No8000 allowance/forwarding. Existing Cloudflare-only public80/443 ingress and every unrelated PF rule/state are retained. The job verifies proxy-out cannot connect to10.8.0.201:8000. LAN listeners may keep using10.8.0.201:8000/radio.mp3; the second IP remains an alias in the same jail, not an exclusive bind or new jail.

Internal CNAMEs use the existing signed ns1 dynamic-update policy, aliasing both names to the existing apex as blog does. Correct existing aliases are retained, different records fail closed, no records are deleted, secondary transfer is observed. No named configuration, zone-file rewrite, service restart or public DNS edit. Proxy-in, portal and blog routing remain unchanged except the single include in proxy-out's http block.

Private native nginx syntax fixture passed with private dummy TLS pair, relocated temp/log files and unprivileged fixture ports. Full real privileged nginx/PF parse checks run in the ONE administrator batch before application disruption. Read-only actual helper preparation against live target passed344 exact paths before addition of certificate source; final updated count/check is bound in release receipt.

## Readiness and Stereo Tool

Vue's absent Boolean readiness prop was coerced to false, producing warnings without failed checks. Actual Vue compiler/runtime regression reproduced that behavior and passed omitted/undefined/null/false/true plus lifecycle cases after an explicit null default. Unknown readiness is displayed neutrally; explicit failed readiness still warns. The qualified frontend was rebuilt with this fix AND the Stereo Tool UI removal, using the existing identical lockfile/node_modules;250 artifacts and complete manifest dependencies verified.

Stereo Tool removal is the already-qualified9402ef3ec implementation, including its Rust engine artifact SHA256 `f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224`. Its29 engine source files match the authoritative source. No rebuild or proprietary replacement. Native NRJ remains unchanged. Prior tests138unit pass/2ignored,20process pass/2 demonstrated unchanged-baseline failures remain accurately recorded in its original evidence.

## Execution and preservation

The fixed job copies hash-pinned code into a root-private launch directory, creates one non-resettable attempt marker and publishes safe progress/final receipts to build-bsd:/repos. It validates/rebacks up touched installed source, engine and assets before stop. The existing native lifecycle stops/resumes the application once (database/Valkey/jail services are not stopped), activating the new engine and PHP source. Certificate replacement itself uses only graceful nginx reload. Prior hash-named frontend assets remain usable by open tabs; manifest is switched last.

Only code paths, imported TLS generation state, base URL/web-proxy/trusted-proxy settings and the default mount's custom public URL are changed. No media path is an allowed hotfix destination. Read-only PostgreSQL snapshots compare all station/account/media/playlist IDs and playlist membership/weights; playback/queue progress is excluded intentionally. SFTP host keys and other environment values must remain identical. TLS change is explicit. No fake history reconstruction.

This is a documented application/engine source hotfix, not a package transaction. Installed package registrations remain unchanged and checksum differences are expected until the next complete package incorporates these changes. Private exact code backups and prior certificate generation remain available. No update/rollback qualification claim is made for package management.

Before DNS publication, a failed operation attempts to restore only this job's prior code/settings/certificate/proxy/PF configuration and resume the prior application. There are no forced kills, database restore, automatic retry or marker reset. After DNS publication, a later verification failure retains the corrected state and evidence for review, avoiding a surprise public rollback. Actual public station page, Icecast-namespace denial and10second MP3/HLS PCM decode/energy checks are performed in the same batch, with HLS media/segment readiness awaited. This is focused functional acceptance, not final production soak qualification.

Sources: preserved0.24.1 implementation and official custom-certificate documentation https://www.azuracast.com/docs/administration/ssl-and-lets-encrypt/ ; Cloudflare Origin CA documentation https://developers.cloudflare.com/ssl/origin-configuration/origin-ca/ ; public root obtained from official cloudflare/cloudflare-docs production/public/ssl/static/origin_ca_rsa_root.pem and cryptographically verified. Default80/443 requirement in upstream docs concerns ACME issuance; custom-origin TLS remains on the existing9443 behind public443.
