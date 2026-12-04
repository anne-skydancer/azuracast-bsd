# M5E — implementation-focused consolidated regression review

Date: 4 December 2026. **Ready for review within the scope below. Stop before the next
engineering milestone. This is not a production-readiness declaration.**

## Governing direction and preserved work

The revised M5E directive prioritizes implementation completion and targeted repairs.
The earlier extended resource attempt was stopped on receipt of that revision; its
partial data remains private diagnostic evidence, with no endurance pass claimed.
One-hour, six-hour and 24-hour qualification is deferred until a feature-complete,
stable release candidate. A bounded-probe entry point now refuses extended durations.

FreeBSD remains the authoritative source/Git/build/qualification environment. Windows
is only the receiving mirror. No production database, system package, infrastructure,
privilege, deployment or Git-push change was made. Supervisor remains temporary.

Accepted 5D commits `86eeb884a`, `ba70559c4` and `1d481dbaf`, all earlier accepted
baselines and their immutable evidence remain preserved ancestors. The M4 binary stays
at SHA-256 `f458d3941b76fd083dd568992b807afd3c85962ff006dc35f37715ef6832b224`;
the accepted 5D candidate stays at
`4c0f3d0066cd660845f4f090047305ddcd8fb6c54c494b80a845c53eecb49970`.
The pre-existing native `tests/Broadcast/.gitignore` line-ending difference is preserved,
unstaged and excluded from synchronization.

The consolidated harness/fixture commit is `3ca4577cd20e50efb55b34d947a85c18dee7b7f8`.
The final qualified repair/dependency profile is
**`782dccee0fe291071caf1975c104d998d9ca7161`**. Its native release binary SHA-256 is
**`df09fe788224d643fb3c2143d7f3b1f01746618c27dad51919ef24af47414ceb`**.
The evidence commit adds records and review documents. Engine source, Cargo manifest,
Composer manifest and accepted control assertions are unchanged; security lock entries
are deliberately updated and independently recorded.

## Demonstrated defects and completed repairs

| Demonstration | Narrow repair | Evidence |
| --- | --- | --- |
| An actor having only Administer API Keys could create a key for a super-administrator through actual middleware; the database gained that key. | `backend/src/Controller/Api/Admin/ApiKeysController.php` checks caller/target authority before creating a token. The denied operation now returns 403 without mutation; legitimate operator-owned and administrator-created keys remain allowed. | `security-before/security-results.json`, `security-after/security-results.json`. This addresses the described GHSA-6774-4m4f-qwjf escalation; it does not certify every delegation policy. |
| An absent target user produced an unhandled 500 response. | Use the application's not-found exception and return 404 without a database mutation. | The same actual-middleware tests, including anonymous rejection and unchanged valid operations. |
| The pinned Composer production set matched 33 advisory entries; a development tool also matched a command-injection advisory. | Update 18 locked packages, staying within existing manifest constraints. Keep the affected Symfony components on the 8.1 branch where constrained; update the required compatible property/type information dependencies. Use a new isolated vendor cache, with scripts and plugins disabled. | Before/after Composer audit JSON, installed-package log and `dependency-changes.json`. Both production-only and all-package scans clear. |
| The Rust lock matched 15 advisory entries plus an unsoundness warning and two yanked-package warnings. Some matches concerned optional lock entries rather than active native features. | Apply compatible, selected Cargo lock updates. No engine source or feature-manifest change, graph redesign or encoder replacement. | Before/after Cargo audit, update transcript and lock changes. Final scan has zero advisory entries and zero warnings. This is lockfile assessment, not proof that every original match was exploitable. |
| Three legacy unit tests attempted to mock a final Station class and failed before their assertions. | Instantiate real Station objects in `tests/Unit/StationPlaylistTest.php`. Existing assertion statements remain byte-identical. | Unit suite now passes seven tests and 22 assertions. |

The isolated new dependency cache does not overwrite the accepted native vendor/runtime
caches. Native package archives/system installations are unchanged. The native package
feed still matches **three findings in two pinned packages**: zstd and Python 3.12.
Those require a fixed private dependency profile and reachability review during immediate
security engineering, not wholesale deferral until release qualification.

## Consolidated results

| Applicable control | Final result |
| --- | --- |
| Rust unit suite | 113 passed; the two default-ignored native codec cases were separately requested and both passed. |
| Foundational native engine process regressions | 22 passed, including live/control responsiveness, bounded ingress, callback isolation and cleanup. |
| Native storage task/filesystem assertions | 19 passed with the updated locked dependency sources; original/reference diagnostic failures remain exactly as expected. |
| Staged integrated local defaults | Five passed with an owned DESTDIR and private PHP/vendor environment. |
| PostgreSQL/application readiness | Migration/repeat/current-schema mapping, existing database refusal, persistence, types, scheduling queries, analytics, backup/atomic restore and actual nginx/FPM/Valkey/Supervisor checks passed. |
| Standalone M4 control | All 16 unchanged assertions passed against the new native binary, including decoded audio and output-failure isolation. Fixture callbacks remain an independent engine control. |
| Complete 5B application slice | Passed with actual application callbacks, persisted state and decoded listener audio. |
| 5C sequential, shuffled and random selection | Each passed 58 calendar/rotation checks, 38 workflow checks and the complete listener/application control. |
| 5D lifecycle/failure recovery | All 67 unchanged checks passed with the new profile. |
| Targeted security repair | All five actual-middleware authority/valid-operation/error cases passed. |
| PHP/static/platform | Syntax, PHPCS, PHPStan level 6 on the production delta, Composer validation and platform requirements passed. |
| Icecast overlay | Generated from a pinned ports snapshot; applying its patch produces the exact accepted repaired source hash. Full package construction is not claimed. |

These controls use owned, unprivileged private PostgreSQL/Valkey/services and loopback
listeners. Broadcast queue entries and callback successes are produced by actual PHP
application behavior. The gateway only forwards, rejects, delays or drops real responses.
M4's fixture callbacks are explicitly separate. Independent/shared library and ownership
assertions remain unchanged. Raw listener evidence is retained losslessly with hashes and
round-trip checks; decoder diagnostics and explicit reconnect records are retained.

The legacy functional suite is **not passed**: its recorded attempt has 24 fixture errors
and one setup-page assertion failure among 27 cases. Most errors occur at assignment to
readonly `ApiKey::$comment`; the setup response lacks the expected title element and
requires investigation. These inherited failures are not suppressed or relabeled as
success, and they are not proof that all corresponding production routes are broken.
Native middleware and broadcasting controls provide their separate, bounded evidence.

## Environment and deviations

Native identities are recorded in `dependency-versions.txt`: FreeBSD 15.1-RELEASE-p7 amd64,
UID 1001, PHP 8.5.13, PostgreSQL 18.7, Valkey 9.1.3, nginx 1.30.8, Supervisor 4.3.0,
FFmpeg 9.0.2, Icecast 2.5.0 with the accepted patch, Rust/Cargo 1.98.1 and Python 3.12.
Exact library/package references, binary hashes and RustSec database commit are recorded.

The final profile intentionally differs from 5D in its Composer/Cargo lock entries and
isolated vendor/binary paths. A baseline consolidation before those updates passed too;
final regressions were repeated because relevant dependencies changed. No claim is made
that the dependency update qualifies native TLS, every codec or all browser/UI behavior.

The 5A adapter retains its actual readiness/repository assertions. Obsolete pre-5B concern
diagnostics are superseded by authenticated 5B–5D controls; a valid feedback identity seeds
the history required by the analytics assertion. Fixture backend mode is explicitly
persisted before HTTP. Codeception bootstrap/module naming is adapted only in a private
copy. Accepted test files/assertions are not weakened. Retired MariaDB integration and
excluded runtime technologies are not applicable production controls.

The dependency profile does not adopt a new upstream application release. Reference
`azuracast-0.24.1` remains pinned; the separately observed upstream main snapshot is
recorded for source comparisons and security/operational review.

## Reproduction

Use the existing unprivileged native caches; rebuild a separate vendor directory from
the committed lock with Composer scripts/plugins disabled. Substitute owned cache paths.

```sh
C="$HOME/.cache/azuracast-qualification/application"
E="$C/milestone5e/engine-target/release/azuracast-engine"
V="$C/milestone5e/vendor/autoload.php"
I="$C/milestone5d/icecast-source/icecast-2.5.0/src/icecast"
export PATH="$HOME/.cache/azuracast-qualification/broadcast/bin:$C/bin:$PATH"
cargo test --manifest-path engine/Cargo.toml --locked --offline \
  --target-dir "$C/milestone5e/engine-target"
cargo build --manifest-path engine/Cargo.toml --release --locked --offline \
  --target-dir "$C/milestone5e/engine-target"
ENGINE_TEST_BINARY="$E" python3.12 -m unittest discover -s engine/tests -v
# Native codec cases additionally require the recorded broadcast/bin directory on PATH.
cargo test --manifest-path engine/Cargo.toml --locked --offline \
  --target-dir "$C/milestone5e/engine-target" -- --ignored
python3.12 tests/Consolidated/run_readiness.py "$C" --engine "$E" --vendor "$V"
python3.12 tests/Consolidated/run_codeception.py "$C" --engine "$E" --vendor "$V" --suite unit
python3.12 tests/Consolidated/run_security.py "$C" --engine "$E" --icecast "$I" --vendor "$V"
python3.12 tests/Consolidated/controls.py "$C" --engine "$E" --icecast "$I" --vendor "$V"
python3.12 tests/Consolidated/verify_native.py "$C"
```

`regression-results.json` preserves exact executed control arguments. Storage input
mappings and dependency identities are archived with its result; staged-default tests
use the private PHP wrapper on PATH and `AZURACAST_TEST_VENDOR` pointing to the isolated
vendor directory. No extended endurance command is part of M5E completion.

## Unresolved risks and next implementation work

The [implementation roadmap](IMPLEMENTATION-ROADMAP.md) distinguishes defects, missing
functionality and qualification requirements and proposes their execution order.
The [security ledger](UPSTREAM-SECURITY-LEDGER.md) accounts for all 38 published advisory
records; open applicability review is not security parity. Operational source comparisons,
native dependency findings and package-build limitations remain explicit.

Recommend **M6 — Security parity closure** first: address reachable outstanding upstream
input/authorization differences and the known native dependency profile, with focused
regressions. Then complete temporal/metadata semantics, feedback reconciliation, storage
recovery, native services, packaging/installation and remaining supported features.

Deferred release-candidate work includes long-form/mixed-codec workloads, staged long
endurance, allocation/cache/DB plateaus, capacity, long failures and final security/deployment
qualification. A long run is not an implementation repair. No permanent Supervisor decision,
new graph/runtime, encoder replacement or production operation is authorized here.

**M5E stops for review. No subsequent engineering milestone has begun.**
