# Native Icecast repair packaging boundary

The official current-release page still identifies Icecast 2.5.0:
https://icecast.org/download/
The qualified source archive SHA-256 is
`d9aa07c7429aec19d950ff6fd425c371f77158cd34ff220fc191b2c186c67c7a`.

On 4 December 2026 the canonical repository's default/master ref resolved to
`1db2c321bf559563ae5f4b6ec874f854f54ebac6`; the matching source still has the two
listener acquisitions without their releases in the administrative client serialization
path. No correction was verified in the inspected release/default branch, and no maintainer
acknowledgement or issue disposition is asserted. No upstream report or external message
was submitted by this work.

The current FreeBSD origin is `audio/icecast` (renamed from `audio/icecast2`). The reviewed
ports snapshot is `4213135db583e4cec375affcc888a3a1d7e0b5be`, with version 2.5.0 and
PORTREVISION 1. `build/ports/icecast_overlay.py` copies that pinned port into a fresh owned
overlay, adds the accepted two-line repair and increments PORTREVISION to 2. It refuses
changed versions/checksums and does not mutate the source tree or system ports.

```sh
python3.12 build/ports/icecast_overlay.py \
  --ports-tree /owned/pinned/ports-tree \
  --expected-commit 4213135db583e4cec375affcc888a3a1d7e0b5be \
  --output /owned/new-overlay
```

Generated inputs, files and native patch verification are archived here. Applying the
ports-form patch to the verified pristine source produces the exact accepted 5D repaired
`admin.c` hash. This establishes reproducible patch inputs/application, not a fully built,
signed or installed package.

A separately authorized clean packaging builder must materialize the overlay into its own
pinned full ports build tree, build/test `audio/icecast` with recorded options and dependency
versions, and verify plist/ABI, ownership, rc.d integration, upgrade/downgrade and shutdown
behavior. Use existing Poudriere testport/bulk mechanisms with an explicitly chosen builder
jail/tree; do not create or change that infrastructure as part of M5E.

Do not repackage the private qualification binary: it was linked against relocated cache
libraries. The distributable package must be rebuilt with standard target prefixes and must
contain no private qualification paths. System packages and production infrastructure are
unchanged. Full package construction/signing/installation remains implementation and
qualification work in the ordered roadmap.
