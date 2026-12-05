# M10 demonstrated defects and qualification corrections

Accepted M1–M9 evidence is preserved. The following distinguishes defects exposed by exercising previously unqualified application background services from defects in intermediate M10 controller candidates and from fixture corrections. Failed candidates are evidence of investigation, not passing final-source qualification.

## Application/integration repairs

| Demonstration | Narrow repair | Retained evidence / final control |
|---|---|---|
| Real PostgreSQL now-playing worker issued a boolean-to-integer comparison and failed | DQL uses boolean `true` | Actual native worker and real station query; no SQL error in final worker output |
| Existing synchronization runner did not enforce Symfony child deadlines | Check the actual process timeout and release the task lock on timeout | `runner-before/runner-probes.json`; focused fixed-mode control |
| Existing finite synchronization loop busy-polled while awaiting children | Bounded 100 ms polling | Before/after wall and CPU measurements; no production resource stability inference |
| Five real Symfony worker message failures caused the command to return success, disguising failure as normal worker rotation | Keep threshold five; count failure events, remove listener finally, return failure at the limit | Separate real Symfony/InMemory failure-exit fixture; final real broadcasting uses the genuine application queue |
| Changing a station backend to None left its previously registered engine alive | Stop the registered retired role through its native owner | `retired-role-before.log`; final disabled-role control and station B decoded independence |
| First administrative station start launched processes without persisting has_started | Match application initialization, persist first activation and write current configuration before start | `initial-station-before-qualified.log`; dynamically started third station actually decoded |
| Deleting a station removed files/processes but left its active Nginx route returning 502 | Reload native Nginx after removing generated station fragments | `deleted-route-before.log`; route previously delivers media, then becomes 404; original stations remain decoded |
| Invalid Icecast port replaced a functioning generated configuration before failure | Structural XML/no-DTD and unprivileged-port preflight before activation, candidate snapshot restoration | `frontend-before.log`; final invalid frontend/backend preserve original hashes and generations. This is not a full Icecast schema validator |

## Intermediate native-controller corrections

| Demonstration / observed native fact | Implemented response | Focused regression |
|---|---|---|
| Native daemon inherits nonstandard descriptors, including PHP action lock | Non-setuid closefrom(3) boundary before fixed daemon exec; own controller locks close-on-exec | Descriptor probe, repeated/eight concurrent starts |
| A locked new owner PID file can precede observable final native process identity | Bounded verified-owner admission, not PID-file-only success | Repeated launches and bounded failing-child controls |
| Procstat occasionally omits a valid native daemon environment vector | Corroborate exact launch-bearing daemon title plus actual executable and immutable identity; otherwise fail closed | Visibility repetition; core identity and session tests |
| Foreground FPM creates a distinct session; child environments may be absent/cleared | Anchor both verified native-parent and observed direct-root sessions; persist immutable observations | Actual FPM pool cleanup; cleared-environment fixture, foreign PID rejection |
| Losing the native parent skipped graceful child TERM in an early candidate | Gracefully signal only verified/recorded child, then bounded escalation if necessary | `orphan-before/orphan-results.json`; fixed-mode orphan control |
| Earlier restart released its lock between stop/start; a later stop could be overtaken | Serialize the entire restart and validate candidate executable before stopping a good generation | `restart-race-before-*`; final concurrent stop/restart and invalid-executable controls |
| Early startup rollback could miss a generation whose readiness failed | Capture newly created generation in finally, rollback only matching generation | Real occupied HTTP port, partial FPM/Nginx startup rollback, original stations preserved |
| HTTP 200 from another process could be mistaken for owned readiness | Verify listener PIDs against owned Nginx/FPM plus actual application JSON | Dedicated negative readiness probe; occupied-port integration |

Signals never target a process solely because it has a matching name or a supplied PID. Unknown ownership and surviving stopping generations fence replacement. These are native control corrections; they do not justify an audio-engine rewrite.

## Fixture/environment corrections

- Historical controls set `APP_ENV`; the actual application setting is `APPLICATION_ENV`. The explicit historical launcher selects non-production comparison, keeping production Supervisor-ineligible.
- Development API error rendering requires JSON content negotiation. The launcher sends and forwards `Accept: application/json`, with detailed errors disabled. Real responses/status codes and all accepted assertions remain intact.
- Historical startup could receive an HTML 502 before FPM's actual socket existed. Only the existing bounded startup loop retries that parse failure; callback failures and assertions are not swallowed.
- The auxiliary occupied-port fixture initially used compiled system Nginx temporary/access-log defaults. Its own private paths and access_log setting were corrected so it reached the real port-conflict test.
- The new dynamic station fixture needed ORM refresh for its derived configuration. No application defect was inferred from stale fixture state.
- Composer reclassification refreshed one GitHub project URL while keeping its source commit. Exact accepted package metadata was restored; all package versions, source and dist identities are now unchanged. Supervisor and XML-RPC alone changed classification to development dependencies.
- A focused-control rerun reused a previously shut-down private state directory with admission closed. It was rerun in a fresh private directory; the failure was a fixture invocation error, not evidence that a fresh application could not start.
- Generated Python bytecode was briefly included in the unpublished integration commit, then removed from the final tree and ignored. No accepted evidence was changed.

The original accepted tests are byte-preserved. The new comparison wrapper is versioned separately. Final exact-source qualification is distinguished from every earlier candidate in the review and manifest.
