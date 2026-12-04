#!/bin/sh
# Interactive native PostgreSQL settings. No database or infrastructure is contacted.
set -eu
case "${1:---local}" in --local) host=127.0.0.1;; *) echo "Use --local; legacy distributed MariaDB configuration is retired." >&2; exit 1;; esac
: "${AZURACAST_PATH:=/var/azuracast/www}"
: "${POSTGRES_PORT:=5432}"
printf 'Database name [azuracast]: '; read -r name; name=${name:-azuracast}
printf 'Database user [azuracast]: '; read -r user; user=${user:-azuracast}
printf 'Database password: '
trap 'stty echo 2>/dev/null || true' EXIT HUP INT TERM
stty -echo 2>/dev/null || true
read -r password
stty echo 2>/dev/null || true
printf '\n'
[ -n "$password" ] || { echo 'Password is required.' >&2; exit 1; }
# Use the application's dotenv serializer to preserve and quote every other setting.
# Credentials go over stdin, never through command text/arguments.
export AZURACAST_PATH
printf '%s\n' "$host" "$POSTGRES_PORT" "$name" "$user" "$password" | php "$(dirname "$0")/write-db-env.php"
