# M7 review — Digital audio timing and playback accuracy

5 December 2026. **Stop at the M7 review gate. No M8, backend rewrite or deployment is authorized by this work.**

Implementation: `53af18048c447db50124703e705c3b726d659533`, on authoritative FreeBSD branch `milestone7/audio-timing-playback`. Harness-only follow-up: `08179323f4e8675ce938e1509c923300f0e27a1b`. The subsequent evidence revision records this review. Windows is the receiving mirror. No production database, infrastructure change, privilege escalation, system package installation or Git push was used.

## Result

The engine now reports a versioned, emitted-frame timeline with separate source occurrences and simultaneous positions during overlap. Application history is created on an emitted start, updated on completion/interruption, and protected by station-scoped PostgreSQL occurrence uniqueness. Public native elapsed time consumes those positions. The native path no longer applies the inherited five-second timestamp correction or three-second SSE delay.

The timing contract is [TIMING-CONTRACT.md](TIMING-CONTRACT.md); source changes and reproducible commands are in [QUALIFICATION.md](QUALIFICATION.md). This is focused intermediate audio qualification, not release-candidate or production certification.

## Repairs and evidence

| Finding | Disposition and evidence |
| --- | --- |
| Disabled crossfade overlapped the analysis windows and shortened tracks, including zero-fade playback. | Sequential cue-trimmed emission; normal zero-fade is gapless. Native before-tests failed; exact PCM/frame tests and real listeners pass. |
| Empty cue ranges replayed untrimmed media. | Half-open cue bounds now permit an empty range. Native before-test failed; rounded cue/source-position tests pass. |
| Preparation/title changes were used as playback notifications; identical title/artist could suppress distinct plays. | Start feedback and stream metadata follow committed PCM support. Actual repeated media and identical display titles have distinct occurrences/history and decoded audio. The original ordering/dedup flaw was established from source; this is not represented as a separate pre-repair native failure run. |
| Prepared transition length could be confused with emitted incoming consumption on interruption. | Return the emitted frame count and advance only the consumed incoming portion. Actual application skip identifies exactly the interrupted occurrence and correlates its shortened source span with listener audio. |
| Incoming head/body handoff generated a spurious interruption/resumption in the first integrated prototype. | One continuous region extends to the source endpoint. Subsequent ordinary transitions have no artificial resume events. |
| Explicit autocue start_next was carried but unused; a prepared head could pass its own following handoff. | Enabled cue handoffs are acted on and incoming lookahead is bounded. The first cue run demonstrated inconsistent later overlap; repaired runs maintain the configured cue interval. |
| Tracks shorter than the analysis window lost every second overlap after their entire source had been emitted as a head. | Reserve a following tail in pairwise automatic transitions. The short-track before-run shows the zero-overlap boundary; the 0.75-second after-run verifies consecutive 4,410-frame overlaps. |
| Live fade-in was compressed into one decoder packet. | The configured fade denominator and cumulative live offset span packets. A native failing regression preceded the repair; packet-partition invariance and partial-chunk gain tests pass. Real M4 listeners preserve AutoDJ/live/AutoDJ order. |
| Same-millisecond durable feedback could be replayed out of causal sequence. | Sort by issued time and numeric event sequence. The native restart-order regression covers sequences 1, 2 and 10. Retry/storage bounds are unchanged. |
| Native elapsed/display used inherited calendar offsets and could follow an old cached occurrence. | Match the sampled active occurrence to committed visible history, expose sampled frame timing, and report unavailable timing honestly when no matching committed occurrence exists. Root public timing omits suppressed/unconfirmed metadata. |
| Graceful stop could omit an end event; shutdown could poll a consumed task handle. | Bounded end-event admission/drain and a finished-task guard. Integrated graceful-stop histories close emitted occurrences; native lifecycle/control cleanup passes. Process-kill end reconciliation remains separate. |
| A valid configured uploads directory still evaluated a nonexistent repository fallback. | Narrow lazy-fallback correction in Environment, reproduced during early startup. A private configured-override assertion and native readiness pass. No deployment path was introduced. |

## Qualified results

- **127 native engine tests passed**, plus **both explicitly invoked FFmpeg codec tests**. Two codec tests remain intentionally ignored in the ordinary unit invocation, not omitted from native qualification.
- **13 deterministic decoded PCM cases passed**: source rates 8–96 kHz, mono/stereo, one-frame and partial-block inputs, fractional rate conversion, a 60-second file processed offline, and exact sequential/overlap boundaries. Seven days of integer clock progression is simulated mathematically, not broadcast for seven days.
- Actual PHP scheduler → PostgreSQL queue → authenticated callbacks → engine → Icecast MP3/HLS AAC → history/public API passes for sequential, normal, Smart's selected sequential branch, explicit cues, repeated identities, skipping and short tracks. Actual decoded listener PCM for cue, skip and short-track cases is losslessly archived with verified round trips and hashes.
- Final candidate **M4: 16 unchanged broadcast assertions passed**. Independent preserved M4 binary: **16 passed**. Encoders, station isolation, live programming, HLS, interruption and recovery controls remain independent of the application slice.
- Legacy **5B and all three 5C orders pass** with the preserved M5E engine and unchanged legacy assertions.
- M7's versioned 5B/5C harness checks lifecycle event/receipt bijection, one start/history occurrence, ordered frames and finite completion, while retaining the other audio, publication, queue, request, schedule, replay and ownership assertions. **5B and all three 5C orders pass**; each 5C order retains **58 calendar/rotation and 38 workflow checks**, including audible requested/scheduled tracks. The final candidate sequential path is rerun after the short-track repair.
- **67 lifecycle/failure controls passed** on the explicitly recorded earlier M7 candidate, including durable feedback replay, database/cache interruption, independent stations, missing storage and cleanup. The later automatic-short-track repair is excluded in that control's disabled-crossfade path; final candidate M4, short-track publication/stop and application readiness cover the final affected paths. This is not a claim that the full 5D suite was run byte-for-byte on the final candidate.
- **19 unchanged storage safeguards passed**. Existing unit controls: **seven tests / 22 assertions passed**. Native PostgreSQL schema/mapping/no-drift, application HTTP, Valkey and temporary Supervisor readiness pass. PHP syntax, PHPCS and PHPStan level 6 on the changed production files pass; the full frontend TypeScript check passes using private native test tooling.

Qualification began on accepted `a46da64c1` with a working-tree delta; per-run source patches/hashes and binary hashes are retained. The final implementation was committed without changing its qualified source bytes. Results from earlier candidates are explicitly identified, rather than relabeled as final-revision executions. Accepted M4–M6 evidence/source and preserved binaries were checked unchanged.

## Failures that were not production repairs

Unchanged 5B/5C controls initially reject the M7 candidate at their literal one-feedback/one-history/one-receipt count. M7 intentionally has multiple lifecycle events per occurrence. Those failures remain in `investigation/`; the accepted files and assertions were not edited. The versioned harness replaces that protocol assumption with stronger phase-specific invariants and retains the other assertions. The unchanged legacy controls pass separately.

One 5D attempt did not observe its armed next-song fault within 20 seconds; a complete rerun passed all 67 checks. The unchanged fallback file is 27.517551 seconds long. A full fallback cycle is consistent with the missed observation opportunity, but the first run does not establish a unique cause. The evidence retains the initial failure and subsequent native pass; it does not silently extend the 20-second assertion or change retry policy.

Fixture corrections are labeled: escaped slashes in a debug TOML path; treating an interrupted span as full-duration audio; aligning repeated frequencies by occurrence rather than the first matching frequency; expecting Smart's full overlap when these fixtures select its sequential branch; and a single-item playlist whose eligibility rules did not provide the intended repeat workload. The repeat test instead uses the normal multi-media rotation with identical display titles and repeated media occurrences.

Short-media qualification starts the application backend asynchronously while the real scheduler runs. Waiting for Supervisor's start response before scheduling exhausted the six-entry short-track queue; that was a qualification bootstrap defect. Initial now-playing publication also needs built frontend assets to render the generic offline image. M7 warms the real scheduler until the first committed history instead of substituting responses or inventing an asset manifest. Frontend packaging/offline asset readiness remains installation work; the uploads override defect itself was repaired and tested.

## Remaining limitations and review decisions

- First/last contribution is exact in engine PCM-frame coordinates. Calendar stamps are emission observations at the chunk boundary; decoded lossy listener classification has 100 ms analysis resolution and 160 ms interval tolerance. No physical speaker timestamp or universal listener latency is claimed.
- Final short-run pacing: 19.685442 audio seconds over 19.633870 monotonic seconds, a 51.572 ms endpoint difference within the stated 120.287 ms observation allowance. This is chunk/sampling phase, not a measured long-duration drift rate. Pacing observations distinguish the sample clock, monotonic request brackets and application-query overhead. HLS decoded duration is not wall-clock elapsed time. The existing >250 ms stall rebase is retained and documented.
- Public static/cached/SSE values are stamped samples. The browser does not invent progression between samples. Smooth UI interpolation and refresh/load policy are not qualified here. A live occurrence without matched committed song history remains available in structural engine timing rather than a fabricated finite song duration.
- Pairwise transitions clip to available material. Arbitrary three-way cue arrangements, future unknown per-track fade overrides and a long fade-out after an already-emitted live disconnect require further qualification, not a graph rewrite in M7.
- Feedback remains bounded at 300 seconds / 64 pending records / 20 KiB per record. More lifecycle events increase receipt/outbox workload. Expired/full-outbox reconciliation, delayed process-kill end closure and exactly-once physical playback are not solved. Future feedback engineering must preserve the occurrence/transaction contract.
- Expected schedule/upcoming times remain calendar estimates; explicit cue handoffs, Smart branch selection, stalls and preparation gaps can change actual onset. Full-buffer preparation remains. Remote/nested storage, native service/installation/upgrade packaging and release-candidate mixed-codec/resource/endurance qualification remain subsequent work.
- M6's separately documented incomplete advisory remains an explicit upstream-information gap; M7 does not make a new security-parity claim.

No one-hour, six-hour, 24-hour or seven-day endurance run was conducted. No backend architecture was selected and no subsequent engineering milestone was begun. The final seven-day uninterrupted test remains a release-candidate gate in a separate qualification environment.
