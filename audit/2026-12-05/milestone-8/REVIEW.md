# M8 review gate

Recommend accepting M8 within its documented bounded implementation and focused native qualification scope. Stop here for review; M9 and Lua integration have not started. PHP/Symfony, native Rust, PostgreSQL and Icecast remain the governing architecture.

Implementation: `0d0abed92b7c2e7b1aa33a5f3c4f9ebd883050fa`. Final native engine SHA-256: `22f8fd6e0891dd2707b3048e95ac346c503261c0d7c666c2aec8f49300586f4b`. `implementation-binding.json` verifies the final application/engine source hashes and binary against the pre-commit qualification runs. Evidence commit identity is the Git commit containing this review. FreeBSD is authoritative; Windows receives the committed delta only after preview and SHA-256 verification. Synchronization receipts are recorded separately.

## Implemented and repaired

- Bounded asynchronous reporting separates renderer offers, durable local admission, delivery attempts, PostgreSQL persistence and acknowledgement. Local filesystem/network failures no longer require the audio pipeline to wait.
- Version 2 preserves M7 emitted-frame, occurrence and causal-sequence contracts. Transactions merge late/start-before-end and end-before-start observations idempotently; completion cannot reopen and metadata cannot resume interrupted audio.
- Compact persistent occurrence evidence survives ordinary record expiration/capacity exhaustion. Unknown tails, lost intermediate detail, bounded eviction and unavailable references remain explicit. Receipt retirement is bounded and causally fenced.
- New execution recovery, authenticated station diagnostics, nullable native start time and public last-confirmed playback distinguish actual current audio from old history. No synthetic end time or frame is fabricated after a kill.

Key source paths: `engine/src/reporting.rs`, `engine/src/feedback.rs`, `engine/src/callbacks.rs`; `backend/src/Radio/Backend/Command/NativePlaybackFeedback.php`, `FeedbackCommand.php`, `backend/src/Radio/PlaybackReporting.php`, `EngineProtocol.php`; migration `backend/src/Entity/PostgresMigration/Version20261205000300.php`; `backend/src/Entity/ApiGenerator/{NowPlayingApiGenerator,SongHistoryApiGenerator}.php`; station service status/profile and existing frontend administration/history components. Versioned controls live in `tests/DurableFeedback/`.

## Native results

139 Rust unit tests, two native FFmpeg codec/HLS controls, 13 offline PCM/frame cases, 19 storage safeguards and seven retained PHP unit tests (22 assertions) passed. The focused real-middleware protocol suite passed 26 checks; actual integrated recovery passed 29; the saturated-outbox suite passed 18; the final-candidate M5D lifecycle control passed 67. Relevant M4 baseline/candidate, M5B, all three M5C orders, readiness and all seven M7 timing variants passed. Native PHP syntax/PHPStan and frontend types passed; PHPCS reports zero errors with retained line-length warnings.

Actual decoded MP3 and AAC HLS audio continued on two independent stations during feedback, PHP, database and journal-write interruptions. Real DJ authentication and live audio passed. Kill-after-commit/before-ack, ordinary kill with pending feedback, crossfade kill, replay, delayed acknowledgement and independent station recovery passed. The retained M4 control additionally exercises actual MP3, AAC and Ogg output. These results do not claim acoustic continuity during a deliberately killed engine.

In the final 30-second short-track outage, station A reached 64 full records and 47 compact occurrence summaries, with 29 compactions and a 127,480-byte journal. Station B remained independent with a 2,251-byte journal. Each process had 19 descriptor rows at that observation. The raw ps observation provides RSS (A 25,144 KiB; B 40,764 KiB), but its original column formatting did not capture a usable CPU percentage; that harness-only formatting was corrected and probed, without claiming a CPU/stability measurement. Backlog recovery took 20.634 seconds while broadcasting continued, producing 79 distinct confirmed A histories and 7 B histories across the run. This is a bounded workload observation, not a resource plateau or capacity claim.

`control-results.json`, per-run source/binary hashes, commands, dependency versions and 67 compressed decoded audio artifacts preserve the evidence. Earlier candidate results, legacy-binary controls and fixture corrections are explicitly distinguished in `QUALIFICATION.md`; they are not relabelled as final-candidate execution.

## Remaining limitations and deferred work

Loss before durable admission, complete journal loss, bounded summary/execution eviction, deleted source references and unobserved final positions can remain unknown. The contract does not promise exactly-once physical playback, lossless arbitrary event rates or a portable monotonic clock across process downtime. Receipt cleanup is activity-driven; history follows the existing retention policy. Local single-owner spools do not authorize two independent malicious broadcasters to share a station identity.

Extended endurance, resource plateau assessment, representative release-candidate workloads, remote/nested storage expansion, permanent rc.d/pkg integration and final deployment/security qualification remain later work. No one-hour/six-hour/day/seven-day endurance, architecture rewrite, Lua integration, production deployment, system package installation, privilege escalation or Git push was undertaken. Accepted baselines and immutable evidence remain unchanged.
