# Correct catalogue-growth comparison and finish deployment — NOT EXECUTED

The WTpIWeS8 comparison proves every original media ID1..2172 was retained; only ID2173 was added. Both complete ID-set fingerprints were reproduced exactly from the captured SHA-256 values. The one playlist and all2,019 membership rows, station/user IDs, SFTP identities/permissions and unrelated environment values are identical. The new row's filename was not captured; it cannot be identified as the offline track from these snapshots alone.

The job erroneously demanded an unchanged media catalogue while normal registration could add records. The repaired snapshot records a private canonical ID vector verified against its count/hash. Every original ID must remain afterward; additions are allowed. Deletion or same-count substitution is rejected. All other protected catalogue/membership, identity and environment checks remain exact; intentional TLS replacement is verified separately. Safe difference details are included in the exported receipt. Regression covers the actual2172→2173 case, deletion, replacement, out-of-order concurrent addition, malformed vectors and protected-field changes. Native PHP snapshot syntax passes.

This continuation REUSES the actual previously constructed and live-verified application archive85008c646a48d3db473a43008e5e0ea409379090d4d56f9f845fbf0a3912676a (runtime sourcea9d4ebd946eb41c6ea5dbb6f045ada8b1502be70) and engine archive4c9cf63db8164b5336d9b779648e75f6bf7dfe61172f8c064dea6275ab66541e (source4cd2747ed2b002a29a17d2b6f25d31023a134a7d). No compilation, package construction, normalization, bootstrap, dependency reinstall or fixture creation occurs. It binds the exact recovered WTpIWeS8 state and preserves every previous marker and archive. Verified owned stop remains mandatory before replacement.

The pending deployment completes custom certificate import (already succeeded in the prior run), dashboard/station nginx routing and internal DNS, then requires actual public MP3/HLS decoding, private Icecast isolation, final full server readiness and media/playlist preservation. HLS derives its actual playlist variant. Broadcasting briefly restarts. No media or playlist is deleted or replaced. Snapshot data and SQL are read-only; only the previously selected public-origin settings are changed. Before DNS publication, failure attempts restoration of this job's prior packages and selected configuration subject to verified process quiescence. After DNS publication, failed final acceptance retains corrected state and evidence; no automatic retry or marker reset.

Current running stack remains the recovered original packages; private MP3 and captured-live HLS audio were independently decoded successfully. No new update run has begun.

Run once on Gatekeeper when authenticating the corrected deployment:

```zsh
doas /bin/sh /home/anne/finish-radio-preservation-fix.sh
```

Jackie retrieves the exported result directly; no user-operated log handoff. Supersedes previous launch commands.

Host SHA-256 `2e423e006f8ec7009485507c93bc343e4e164ffe53643746b50f008be403caa4`
Bundle SHA-256 `daec54c9300c5802f4664a67f4110d03304af00dd56a47a3bebe4270ed5b879d`
Wrapper SHA-256 `ab3a754d4374e49d5629e79ec7905e641fb5ed7720948df70776047a44ce4b72`
Frozen native directory `/home/anne/.cache/azuracast-qualification/application/milestone11/radio-combined-review.4s2a25yg`
Orchestration revision `e665523dc963e033e335658dc7ffbb1b8654e516`.

The private certificate key stays outside Git and this review bundle. Existing production-readiness and endurance limitations remain; no release-candidate acceptance is claimed.
