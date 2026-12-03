#!/bin/sh
# Isolated diagnostic only. No configured station or production service is used.
set -u
probe_config=$(mktemp /tmp/azuracast-audit.XXXXXX)
trap 'rm -f "$probe_config"' EXIT
cat > "$probe_config" <<'CONFIG'
[station]
id = 1
name = "Isolated audit"
[control_api]
bind_address = "127.0.0.1"
port = 0
api_key = "audit-only"
[callbacks]
base_url = "http://127.0.0.1:9"
api_key = "audit-only"
station_id = 1
[paths]
log_file = "unused.log"
[harbor]
enabled = false
CONFIG
RUST_LOG=info /repos/azuracast-bsd/engine/target/debug/azuracast-engine --config "$probe_config"
probe_exit=$?
printf 'engine_exit_code=%s\n' "$probe_exit"
exit "$probe_exit"
