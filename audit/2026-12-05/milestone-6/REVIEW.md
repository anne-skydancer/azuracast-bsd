# M6 review — Security parity closure

5 December 2026. **Ready for review within the scope below. Stop before M7 or a backend rewrite.**
FreeBSD is authoritative; Windows receives a previewed, hash-verified mirror. No production
infrastructure changes, privilege escalation, system package installation, deployment or Git push.

## Implementation and evidence revisions

- `0cc86f726`: reachable application security repairs, additive PostgreSQL migration, corrected
  private dependency provisioner and focused native controls.
- `e28b9275a`: preserve printable Unicode/space DJ names while rejecting unsafe path names;
  qualify public/internal route separation through distinct native HTTP listeners.
- `360f91cde`: read trusted proxy addresses through the existing environment-file mechanism
  and wire the middleware to the actual configured environment.
- `1620b30a4`: short private readiness sockets/interpreter selection, retaining accepted assertions.
- The final evidence commit contains this review, dispositions, reproducible commands,
  sanitized results and losslessly archived listener audio. It does not change the engine.

Accepted M4, M5A, M5B, M5C, M5D and M5E commits/evidence remain immutable ancestors.
`tests/Broadcast/.gitignore` retains its pre-existing native CRLF-only difference, unstaged.
Legacy functional assertions, accepted integration controls, engine source/manifests,
Composer/Cargo locks and the qualified engine binaries remain unchanged by M6.

## Reproduced defects and repairs

| Boundary | Demonstrated incorrect behavior | Repair and focused native evidence |
| --- | --- | --- |
| Private station API | A logged-in user without station rights could use a private station's anonymous-function routes. | Require that station's View permission; own station succeeds, foreign and anonymous calls fail. |
| Waveforms | Station-only media user could overwrite another station's waveform. | Both waveform routes require station Media permission; valid own-station writes succeed. |
| Profile editing | Profile-only callers could read/replace broadcasting passwords and sensitive service/configuration fields. | Filter those fields for callers without Broadcasting; profile metadata remains editable. |
| Vue profile | View-only callers received Icecast passwords. | Return secrets only with Broadcasting permission; authorized credentials remain available. |
| Mount editing | Mount-only callers could persist arbitrary intro paths and raw frontend configuration. | Ignore direct intro_path writes and restrict custom configuration to Broadcasting. Dedicated intro upload remains the mechanism. An empty filtered JSON body cannot be reparsed into the rejected input. |
| Podcasts | A podcast manager could bind an independent station playlist. | Require matching, explicitly shared podcast storage; own and deliberately shared storage succeed, independent storage fails before flush. |
| Global relay updates | A station-only user could create/change a global relay and its associations/cache. | Global Stations authority is required for POST; authorized administration succeeds. |
| Remote fetch / webhooks | Local-file playlist reading and private HTTP destinations were accepted; redirect/DNS policy was incomplete. | Guard every webhook transport, remote playlist fetch and relay polling request. Validate all resolved A/AAAA answers and pin the selected address for cURL. Remove redirect handling, prohibit transport-proxy bypass, and restrict schemes/URL credentials. Preserve deliberate private services through upstream's administrator-only filter_local_user_urls setting, default true. |
| Account recovery / forwarded URI | Arbitrary clients could set the effective host; reset cleared 2FA and completed login. Proxy chains/ports could also throw. | Trust exact configured peer IPs only; handle chains/ports and malformed values. Recovery requires the configured canonical base URL, preserves 2FA and incomplete login state, changes the password and revokes the persisted token. |
| Timezone / temporary Supervisor | A timezone carrying quotes/newlines passed entity validation and reached unescaped service environment syntax. | Validate timezone identifiers and independently reject unsafe environment keys/values. Valid timezones continue to work. |
| Streamer names | Path separators were accepted at the shared recording/DJ identity boundary. | Reject separators, control bytes and dot/dot-dot names while preserving printable Unicode and spaces. Native recording itself remains unimplemented. |
| Query sorting | Invalid sortOrder became DQL syntax and caused a server error. | Reduce it to ASC/DESC before query construction. |
| CSV / public playlists | Spreadsheet formula text was exported unescaped; CR/LF in names introduced playlist entries. | Escape bulk CSV cells and unescape the established format on import; normalize line separators at playlist serialization. Stored display metadata is not rewritten. |
| Shared on-demand media | Another station's eligible playlist could make a shared file downloadable. | Require an enabled, on-demand playlist belonging to the requested station. Sharing storage does not share playlist eligibility. |
| Folder operations | Similar directory prefixes and LIKE wildcards selected unrelated folders. | Match the exact directory or escaped child prefix; test sibling and underscore names. |
| Batch ownership | A valid station object became unrecognized after an entity-manager clear. | Compare persisted identifiers while retaining foreign-station rejection. |
| Download routing | Percent/special characters were not encoded per segment; sibling prefixes matched X-Accel roots. | Encode segments and require a directory boundary. |
| Invalid cover art | Decode errors escaped the expected processing error; failure markers were cleared and images repeatedly queued. | Classify undecodable covers, retain markers until modification, skip unchanged failed covers and clear markers after success. Remove raw exception argument traces from artwork logs. |

Before-repair evidence uses a detached native worktree at accepted `7489eaa63`, with the
same focused test assertions. It recorded 38 failed checks among 54 controls; **that is
not a claim of 38 distinct defects**. Reproduction used harmless private canaries, local
witnesses and disposable databases. No executable payload or production target was needed.

## Native results

- **61 focused application/security checks passed**, including actual middleware, positive
  operations, denied operations and persisted-state checks.
- **17 outbound transport checks passed**. A real loopback witness received only the two
  deliberately administrator-allowed requests, and no denied-destination or redirect-target
  requests. A read-only fetch from official upstream source succeeded. Mock transport option
  inspection is labeled separately from real transport observations.
- **Five accepted API-key security controls passed** in the corrected private runtime.
- **19 unchanged storage safeguards passed** against the repaired CheckMediaTask.
- Independent **M4: 16 broadcast assertions passed**, using the preserved M4 engine binary.
- **M5B complete application slice passed**, with actual decoded listener audio.
- **M5C sequential, shuffle and random passed**: each retained 58 calendar/rotation checks,
  38 workflow checks and actual requested-track listener evidence.
- **M5D: 67 lifecycle/failure controls passed**, including queue/feedback replay, ownership,
  storage absence, database/cache interruption, independent stations and final cleanup.
- **Legacy unit controls: seven tests / 22 assertions passed.**
- PostgreSQL fresh baseline plus additive migrations, mapping/schema-no-drift, repeat
  migration, data-type/analytics and backup/atomic-restore assertions passed. Real nginx,
  PHP-FPM, Valkey and temporary Supervisor HTTP readiness assertions passed.
- PHP syntax, PHPCS and PHPStan level 6 on the changed production files passed.

Each decoded PCM archive has an original PCM digest, archived digest, format/sample count
and verified lossless round trip. Database/callback/listener records are retained alongside
it. Database state alone is not represented as audible playback evidence.

### Exact qualification scope and deviations

The complete broadcast/scheduling/lifecycle controls ran at `0cc86f726` in a detached native
qualification worktree. Only private broadcast-cache paths were substituted in copies of
nine test files; the authoritative accepted controls remained unchanged. This allowed the
corrected zstd library to be selected by the private broadcast runtime as well. Assertions
were not removed, weakened or replaced. `private-control-adaptation.json` records both hashes.

The subsequent production changes are limited to preserving safe printable DJ names and
reading proxy trust through the existing configured Environment, with its event wiring.
The final application/security and readiness tests qualified these changes on `360f91cde`.
The engine, encoder, scheduler, queue/feedback and lifecycle implementations are unchanged
between those revisions. `source-preservation.json` records this bounded final delta.

The consolidated driver's first readiness run failed because the longer private cache
prefix exceeded FreeBSD's AF_UNIX socket limit. The failure and Supervisor message remain
in the evidence. `tests/SecurityParity/run_readiness.py` selects short sockets in the
already-private PostgreSQL socket directory and the private Python interpreter; the same
accepted assertions then passed. This is a qualification-path adjustment, not an
application repair or a weakened assertion.

No new one-hour, six-hour, 24-hour or seven-day endurance run was performed. Unchanged
foundational engine/process/native-codec evidence from accepted M5E is carried forward,
not rerun as an expensive investigation. Legacy functional fixture/setup failures remain
explicitly unpassed; their assertions are preserved. No PHP framework rehabilitation was
undertaken. The new settings toggle's admin API is qualified; browser/full frontend build
qualification remains outstanding.

## Advisory and operational review

All **38 official advisory records** and **17 supplied operational commits** have individual
source-backed dispositions in `ADVISORY-DISPOSITIONS.*` and `OPERATIONAL-DISPOSITIONS.*`.
The refreshed official API returned the same set, without pagination. Removed Liquidsoap/
SHOUTcast execution paths are scoped exclusions with shared/native-boundary review.
Existing M5B/M5C ownership and M5E API-key repairs are retained, not restarted.

**GHSA-x26x-pwg9-3xmr remains blocked by insufficient public detail:** its published summary
is “draft” and body is “H”. No actionable affected path is identified. Maintainer/reporter
information is required; it is not silently marked fixed or non-applicable.

The operational review also exposes **missing grouped-playlist functionality** (no native
StationPlaylistGroup/group-slot implementation) and absent upstream status fields
stationHasStarted/stationNeedsRestart. These are implementation/API compatibility gaps,
not proof that accepted ordinary rotation/readiness controls failed. They remain feature
completion work subject to the backend decision. No wholesale upstream rebase occurred.

## Corrected private dependencies

- **zstd 1.6.0** was built from the pinned official release archive into private application
  and broadcast profiles. Source/archive/library hashes and native build/test commands are
  recorded. Upstream native unit/fuzzer control completed 100 iterations (101 reported test
  iterations). This verifies the replacement component; it does not claim an application
  exploit of the earlier library was demonstrated.
- **Python 3.12.16_1 plus security backports**: apply the upstream POP3/IMAP control-character
  checks to the copied standard library. Reproduce both original injections, reject 66
  control-character cases without a transport write, and preserve two legitimate commands.
  The private interpreter loads those exact patched modules. A clean provisioner replay
  reproduced the profile; accepted caches were not modified.
- The refreshed raw package-feed audit has **two broad Python package-version matches**.
  They remain visible and are disposed by source-backport/runtime evidence. The package
  version was not fabricated and no advisory was suppressed to manufacture a clean scan.
  A distributable patched package/revision is still a later packaging requirement.
- Composer/Cargo lockfiles and the accepted vendor/engine profile are unchanged from M5E;
  fresh locked-profile scans also return zero advisories/warnings. M6 does not infer
  application, frontend, host or release security parity from those scans.

`tests/SecurityParity/provision_profile.py` refuses an existing output, preserves its input
and never installs system packages. Temporary Supervisor remains an integration dependency,
not an approved permanent production service design.

## Remaining limits and review decision

Remaining qualifications include full UI/frontend dependency/build coverage, external
reverse-proxy/TLS deployments, host-created symlink/mount boundaries, remote media staging,
recording, artifact/package signing and the one advisory without usable public detail.
A secure-by-default destination policy is implemented and configurable; full native remote
stream staging/broadcasting is not claimed. Existing transition timing, five-second display
adjustment, feedback reconciliation, restart and storage limitations remain in the roadmap.

The PHP/Go/Rust feasibility study is still an architectural decision gate. No backend
rewrite, substantial new PHP architecture, permanent service integration or product
packaging expansion was started. Portable security contracts and the ordered next work are
in `PORTABLE-CONTRACTS-AND-ROADMAP.md`; the separate frozen-candidate seven-day environment
plan is in `RELEASE-QUALIFICATION-PLAN.md`.

**Recommendation:** review M6, then authorize M7's native timing/playback contract. Resolve
or replace the inherited five-second adjustment using measured behavior; do not copy it
into another backend. Do not begin M7 or a backend rewrite before explicit authorization.
