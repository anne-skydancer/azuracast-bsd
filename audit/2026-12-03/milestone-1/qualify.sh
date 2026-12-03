#!/bin/sh
# Run in the authoritative isolated build jail; preserve every exit code.
set -eu
cd /repos/azuracast-bsd
out=audit/2026-12-03/milestone-1
(cd engine && cargo check --locked) > "$out/final-check.txt" 2>&1
(cd engine && cargo build --locked) > "$out/final-build.txt" 2>&1
(cd engine && cargo test --locked -- --nocapture) > "$out/final-unit-tests.txt" 2>&1
python3.12 -m unittest discover -s engine/tests -v > "$out/final-process-tests.txt" 2>&1
(cd engine && sha256 Cargo.lock && rustc --version && cargo --version) > "$out/final-dependencies.txt" 2>&1

{
    if command -v ffmpeg >/dev/null 2>&1; then
        (cd engine && cargo test --locked -- --ignored --nocapture)
    else
        echo "SKIPPED: two FFmpeg integration tests; native FFmpeg is unavailable."
    fi
    if command -v php >/dev/null 2>&1; then
        php -l backend/src/Radio/Backend/Command/AbstractCommand.php
        php -l backend/src/Controller/Api/Internal/EngineCallbackAction.php
        php -l backend/src/Radio/Backend/StreamEngine.php
    else
        echo "UNQUALIFIED: native PHP lint/runtime and application tests; PHP is unavailable."
    fi
    echo "UNQUALIFIED: actual Icecast/HLS listener decoding, production workload capacity, and long native soaks."
} > "$out/final-qualification-limits.txt" 2>&1
sh -n freebsd/webapp/build-engine.sh
