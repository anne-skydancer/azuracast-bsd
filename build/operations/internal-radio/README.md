# Persistent internal station publication

One finite Gatekeeper operation for the existing radio.skydancerfamily.net
and entanglementsradio.skydancerfamily.net names. No package/player/backend
changes, no direct Icecast publication, no PF/UDM or public proxy changes.

Source of truth is the FreeBSD checkout. `prepare.py` derives the private
station route allowlist from the hash-bound existing public nginx routes.
It freezes `plan.json` and `stations.conf`; neither file contains credentials.
The final persistent filename is `conf.d/zz-radio-stations.conf`, preserving
existing default-vhost ordering. Forwarded Cloudflare identity headers are
cleared on private traffic. Upstream HTTPS remains verified.

## Execution and credentials

The reviewed launcher copies the batch and inputs to a new root-private
directory, verifies both SHA-256 bindings, and runs its attached preparation
phase. One normal doas authentication is followed by the existing encrypted
PKI dataset unlock and existing Infrastructure CA signing-key prompts. Only
the native credential programs read the terminal. Passwords are never passed
as arguments, recorded, exported, or requested in chat.

The existing offline CA is temporarily unlocked/mounted. A new RSA3072 key
and a one-year two-name SAN certificate are issued using the established
Infrastructure CA and archived in its encrypted deployment directory. No CA
key is exported. The mount/key state is restored before routing changes.
No change to canmount, keylocation, trust roots, CA policy or CA keys occurs.

The finite routing transaction detaches after issuance. It installs the new
leaf key/full chain and private nginx include, validates the complete nginx
configuration, and gracefully reloads only proxy-in. It checks private IPv4
and IPv6 API routing and actual decoded MP3/HLS audio for both stations on
both the private and unchanged Cloudflare-facing paths before publishing DNS.
Public checks originate on Gatekeeper through Cloudflare; they are not a
physical external/mobile-network vantage point.

Only the two station RRsets are changed on the authoritative primary using
native PowerDNS utilities: CNAME becomes A/AAAA for proxy-in. The zone is
rectified, its SOA increased, and its existing secondary notified. Targeted
authoritative/recursive caches are purged; stored readback on both servers
and recursive answers are checked. Existing DNSSEC mechanisms are retained.
The previous TTL permits up to five minutes for existing packet caches.

## Evidence and recovery

Root-private logs, listener captures and the previous target RRsets remain
in the job directory. Numbered root-owned safe JSON exports in Anne's home
provide direct monitoring without further privileged collection commands.
Native failures include bounded redacted diagnostics. No private keys,
passwords, full zone/configuration data or decoded audio are exported.

Before DNS publication, a failure disables the new nginx include and reloads
the prior configuration. After DNS publication, a failure restores only
owned target RRsets with a newer SOA, retaining the validated private TLS
endpoint for clients which already cached its addresses. Concurrent foreign
changes stop automatic recovery. A newly issued certificate and CA serial/
index remain historical facts; CA state is never rewound. All evidence and
the one-attempt marker are retained. Nothing automatically retries/rearms.

## Scope and limits

Persisted records and includes survive their normal service/jail startup;
this batch does not reboot the host or jails. It does not modify existing
application files, library storage, playlists or database state. Listener
history/listener counters continue their normal broadcasting activity.

Trusted LAN clients using ns1/ns2 receive the private route. Clients using
the isolated UDM Wi-Fi resolver or public/secure DNS are outside this DNS
path; no network-isolation policy is broadened. Windows/browser delivery
must be observed after the batch. The separately observed Edge live-MP3
parser delay is not claimed repaired by a routing change. No player work-
around, codec change or browser security setting change is included.

## Focused preparation checks

`test_contract.py` uses the actual read-only DNS exports (including secondary
RRSIG records), CNAME cutover and partial-failure restoration, idempotent
target updates, and same-origin HLS reference validation. `test_native.py`
runs these tests and native nginx -t in an owned disposable fixture with a
dummy certificate and temporary local test ports; no service starts. Production nginx -t
with the actual issued certificate is part of the one routing batch.
