# Installed PostgreSQL workflow qualification batch — prepared, not executed

Initial fresh 20/upgrade 22 assertion phases have passed. This batch uses the same 75 installed packages, m11pgqual fixture identity and immutable application code/fresh vendor. It adds fixed test scripts only to the dedicated qualification input. No package install, service enablement, production database or native bootstrap binding is involved.

## Intended assertions

The actual scheduler generates PostgreSQL queue rows from synthetic station/media/playlist fixtures. Separate PHP processes synchronize at barriers and invoke the real next-song command. Tests assert distinct and identical concurrent claim behavior, persistent claim replay, required transaction context, rollback and valid retry. Two station libraries remain independent.

Real current-protocol feedback commands exercise concurrent identical delivery, replay in a new PHP process, event-ID payload conflict, foreign station identifiers, frame-based completion, expiration and retained-observation reconciliation. Positive replay compares logical queue/history/receipt/reporting state while allowing legitimate retention-clock advancement. Denied cases additionally compare cutoff state. These tests are at the application command boundary; HTTP authentication/middleware and physical audio are not requalified by synthetic reports.

Existing native azuractl dependency probes check ready, nonexistent role, incomplete schema, stopped server and recovery. No password-authentication claim is made for private local-trust sockets. A restarted server must retain logical queue/history/receipt state; this uses a new application process and does not promise automatic in-process retry.

The batch then copies the actual stopped database checkpoint from the earlier failed upgrade run, points the COPY at a new private socket and invokes the real application --bootstrap setup. It requires the retained user and baseline-only migration ledger, complete upgrade and identical retained user data/current schema. Complete original-cluster file hash ledgers before/after demonstrate that the failed checkpoint was not changed. All old evidence remains preserved.

## Controls and limits

The administrator wrapper verifies original source/runner hashes, exact installed inventory, package checks and empty owned standard backup directory. A new private cluster/run is used; commands have SQL/lock/process bounds. Existing native ownership is unchanged. The fixed migration backup directory remains an explicit separate M11 path/recovery integration concern. The prior successful fresh and upgrade phase assertions are not repeated.

Native shell/PHP syntax, denial guards and a no-database current-protocol frame/identity smoke check pass. The new installed workflow harness has not run. Evidence must distinguish harness/environment defects from demonstrated application defects; no accepted assertion is weakened. Synthetic metadata fixtures are not valid audio files and make no decoding/playback claim. No graph/runtime/encoder/storage architecture work is included.
