# Milestone 1 authoritative baseline

Baseline revision: `28e163ab035e4c41afcc371c2b29775ad760d02a`.
Authoritative source/build/commit tree: `bsdbuild:/repos/azuracast-bsd`.
Branch: `milestone1/phase-zero`.
Date: 3 December 2026.

All 1,781 initially modified tracked files were compared byte-for-byte with their HEAD blobs: all differences were CRLF versus LF only, with zero substantive differences or mode-only changes. No blanket reset or normalization was performed. Touched implementation files use LF; unrelated CRLF files remain untouched. Existing untracked `.vscode/` files are preserved. Ignored build output is not source and will not be synchronized.

The local audit directory did not exist remotely. Its explicit rsync dry run showed only additions, then those documents and diagnostic results were copied without deletion. The amended brief and Decision Memorandum 3 are preserved here as governing source documents; their implementation scope is constrained by the user's Milestone 1 authorization.

Cargo.lock SHA-256: `702aafed6bc9504bcd22e12adfb35073462add183d2b265b143dae8d13efc032`.

Native procedure, serialized in the authoritative tree:

```sh
cd /repos/azuracast-bsd/engine
cargo check --locked
cargo build --locked
cargo test --locked -- --nocapture
cd ..
python3.12 audit/2026-12-03/reproduce.py engine/target/debug/azuracast-engine
```

Run process regressions with `python3.12 -m unittest discover -s engine/tests -v` once introduced. Native FFmpeg and PHP are absent at baseline; their integration tests must be reported explicitly as skipped/unqualified. Compilation, unit tests, isolated integration and actual listener qualification are distinct evidence classes. No production service/database or remote Git repository is changed by this procedure.
