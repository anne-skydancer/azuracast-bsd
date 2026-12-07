# Installed station-start investigation — actual error pending

## Verified progress and boundary

The fourth authorized attempt reused both exact qualified archives and passed installation: 62 packages retained, 49 installed, all 111 selected package payloads checked. Administrator bootstrap, native readiness, first-run/assets, denied entry controls, cron, SFTP storage denial/workflows and broadcast-fixture creation passed. The application is NOW INSTALLED AND INITIALIZED; services may remain running. Preserve all database, fixture, station, credential, service and filesystem state. No package-cycle or jail restart was reached. Consumed manifest: cf7bd1e70b10e9ebf567d14bd7c561e672ec3da828f74c02fa137cbce16eb235. Curated archive SHA-256:73d3031c9fbc4e5e6e7fdcae4ba16562d0899fe19b96cf52279ef25a252cf3c9.

Command `azuractl start --station 4 --json` under azuracast returned 1 after 0.0915 seconds. The outer traceback points to the failed command, not the underlying cause. The actual combined stdout/stderr is `/jails/azuracast-test/var/tmp/m11-installed-evidence.ryXYyWKe/station-start-a.log`. A read-only test as existing anne returned unreadable; evidence parent is root-owned mode0711. No file content was obtained, no permission broadened and no bypass attempted. An unprivileged process listing did not provide useful service visibility; it is NOT evidence that services stopped.

## Source trace: verified, not a root-cause claim

Application/package source remains dae587a367e56479aba2202de0fb7312b9dd08ab, packaging23cb9b08d25b979279d1b47776ad3a8818676c89. Sources inspected:

- `freebsd/distribution/azuractl.sh:3-16`: equal real/effective unprivileged identity required; default installed env/data paths exported; PHP CLI entry executed. Root would return77, whereas observed exit is1.
- `backend/bin/azuractl:40-83`: start, numeric station4, --json and default all roles are valid inputs. CLI parsing alone does not demonstrate a defect.
- `backend/bin/azuractl:135-172`: first activation selects frontend then backend, loads the enabled station, persists has_started before configuration/route generation, validates/writes configuration and starts adapters. Therefore failure can leave legitimate partial station/config state. Do not assume no state mutation simply from exit1 or short duration.
- `backend/src/Radio/Configuration.php:108-163` and `204-259`: initialize, local-service/enabled/started guards, backend/frontend verification, native adapter file generation/rollback and conditional activation. There are several failure points before or during launch; duration cannot select one.
- `backend/bin/azuractl:255-266`: exception output is a source-safe message for Native/CLI/allowlisted Environment errors, otherwise a generic dependency/application error. --json does not guarantee structured exception details. A generic message may still be insufficient to establish the hidden application exception.
- `tests/NativeDistribution/installed_slice.php:19-66`: nonrepeatable fixture creates two independent station media/playlist sets, switches to StreamEngine/Icecast/HLS and records identifiers; no manually injected queue/callback. Replaying setup would collide with its manifest guard and risk duplicated state.
- `tests/NativeDistribution/installed_acceptance.py:73-93` and `235-243`: application identity is selected through su, command stdout+stderr saved root-private, and unexpected exit aborts. The outer curated traceback deliberately does not copy arbitrary private logs.

No application/fixture/CLI repair is justified yet. No runtime application code or installer was changed for this investigation. No bootstrap, station control, package action, database command, acceptance/rearm or jail operation was performed.

## One fixed diagnostic handoff prepared — NOT EXECUTED

The accompanying collector reads only the fixed station-start-a log (regular root-owned single-link <=64KiB, no symlink component), snapshots stat metadata for a fixed short list of application/config/station paths WITHOUT reading configuration contents, and reads only the named qualification jail identity and bounded process metadata (UID/PID/parent/state/executable name; no arguments/environment). It invokes no PHP, SQL, package utility, service command or scoped launcher. It writes only a new root-private evidence directory and a <=64KiB allowlisted JSON handed off through the existing unprivileged build-bsd evidence mechanism. Raw command text stays private. Exact error strings are exported only if they equal literal known-safe Native/CLI/Environment messages from the immutable application source. Unknown text is counted/hashed, never shared; structured output is restricted to fixed station roles/phase/identity integers. No secrets/config values are exported.

Focused native sanitizer/no-follow/bounds tests passed, including a secret canary, safe status projection, symlink/parent-symlink/hardlink/owner/oversize denial and unprivileged collector-entry refusal. The actual privileged collector and live-data branches remain UNEXECUTED; syntax and fixture success do not claim installed diagnostic execution. No new dependency or access grant was introduced.

The complete future root action is ADMINISTRATOR-READONLY-HANDOFF.txt, one doas context with a private copied/hash-verified standalone script and existing host Python. It changes no approval/doas rule and consumes no acceptance attempt. The coordinating chat reviews first; Anne needs no action now and must not relay messages. Only after explicit administrator approval may that one collector run. The agent then retrieves the bounded JSON itself through existing anne access. If only a generic CLI error is available, state that remaining limitation before any further diagnostic or repair proposal.

## Initialized-state continuation is a separate review

Do NOT remove fresh-install guards, reset data, rerun bootstrap or propose a blind full acceptance. Once the actual error is understood, any repair must have a demonstrated cause and focused verification, and any continuation must explicitly bind the existing initialized installation/station identities, preserve successful package/bootstrap/SFTP evidence, and cover only remaining necessary tests with a reviewed fixed-state contract. Package-cycle/jail boot/after-boot and final acceptance remain outstanding. No continuation or privileged operation is authorized by this report.
