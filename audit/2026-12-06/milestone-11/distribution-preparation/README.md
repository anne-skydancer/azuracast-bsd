# M11 remaining distribution preparation — 6 December 2026

Authoritative source checkpoint: `2e531489a26d04d0ecad334f8b2b9f1d07d918e7`, branch milestone11/native-distribution. Shared bootstrap core qualification remains at `d6fe04f042c88dc5c97b941fa1b958a9be4b2ab7`; accepted M1–M10 evidence is unchanged. M11 remains in progress.

## Prepared inputs

`build/ports/m11-runtime-overlay/runtime-origins` selects 35 runtime roots against ports `a30068d7f5bed23d68a3fdf398fa4cae82498cdc`, Poudriere 3.4.8 and FreeBSD 15.1-RELEASE-p8/amd64. Native make-variable queries returned no IGNORE/BROKEN conditions for all roots. `runtime-inputs.json` records effective options, dependencies and the provider for every Composer-required PHP extension. These are source metadata checks, not successful builds.

The accepted patched Icecast port was copied byte-for-byte. The new Centrifugo binary port uses v6.10.4 / `92e02bd5ef29d2684f41c40e9e5bd8cac2865575`. All 559 files in the published module zip matched the preserved commit source. Its build recipe uses upstream's actual internal/build Version and ReleaseTime fields, checks go.mod/go.sum identity and rejects an unstamped 0.0.0 executable after build. No new lifecycle owner or Go runtime service is added. Go 1.27 is a build dependency. Full native Centrifugo parity remains unqualified.

The second set is deliberately separate from accepted m11deps packages. Candidate deviations require review and focused native qualification: Valkey 9.2.1 versus accepted 9.1.3_1; nginx 1.30.8_5,3 versus 1.30.8_1,3; FFmpeg 9.0.2_5,1 nox11 with LAME/OPUS/VORBIS enabled. PHP remains 8.5.13_1 and PostgreSQL18 remains 18.7. No candidate replaces an accepted dependency baseline merely by being selected for construction. Vulnerability assessment and dependency/security gates remain mandatory; no build audit bypass is supplied.

The deterministic runtime overlay archive is recorded in runtime-overlay-bundle.json. A separate deterministic application **source-only** archive contains 1,819 members from the exact committed checkpoint; its hash and complete member ledger are in application-source-inputs.json. It excludes the root Composer vendor tree, tests/evidence, private runtime state, caches, Git history and Docker utilities. Existing .gitinfo metadata is generated for the application's established Version reader. This is not a complete installation payload: vendor, frontend assets, engine/helper executables and installation manifests still require reproducible construction. Engine sources and daemon helper remain unchanged from accepted M10 receiving revision 552507d786a666011aab35f4f50504243ad15298.

## Execution order and outstanding gates

1. Administrator-controlled runtime candidate build, using the separate handoff below; preserve actual manifests, options, vulnerability outcomes, hashes and logs. No installation into either jail is requested by this batch.
2. Complete source-based application, locked production Composer vendor/frontend, engine and helper package payloads. Node source pin is 24.14.0. Verify build-tool availability and offline/pinned dependency inputs; do not ship the private qualification vendor tree.
3. Finish concrete CLI provisioning and bindings: trusted service identities/ownership, local PostgreSQL/Valkey, generated service configuration, validated readiness and interrupted-install recovery. Existing core tests inject these infrastructure operations; they do not prove installed implementations exist.
4. Prepare an exact, administrator-reviewed installed-package batch in azuracast-test, then qualify actual CLI bootstrap, installed services and startup/shutdown/boot. Resolve privileged-port handling explicitly without granting PHP root access or introducing another lifecycle owner.
5. Qualify mandatory SFTPGo application authentication/permissions, independent/shared storage, recursive bulk uploads, interrupted/resumed transfers, completed-file discovery, foreign-station denial and missing-mount protection. Complete configuration, TLS/reverse-proxy, upgrade, rollback, recovery and log-rotation tests.
6. Only after shared and actual CLI qualification, introduce the optional temporary web interface: detected display offers CLI/default or web; web selection publishes URL/port and exits the CLI. Headless defaults to CLI. No GUI is implemented or launched by this preparation.

No package construction/installation, running-service change, privilege escalation, production modification or Git push was performed. No M12 or Lua work began. Accepted storage, lifecycle, audio and endurance limitations remain in force.
