#!/bin/sh
# Immutable installed entry point; application configuration is read by unprivileged PHP.
effective_uid=$(/usr/bin/id -u) || exit 77
real_uid=$(/usr/bin/id -ru) || exit 77
effective_gid=$(/usr/bin/id -g) || exit 77
real_gid=$(/usr/bin/id -rg) || exit 77
if [ "$effective_uid" -eq 0 ] || [ "$effective_uid" -ne "$real_uid" ] || [ "$effective_gid" -ne "$real_gid" ]; then
    echo "Run azuractl as the configured unprivileged application account." >&2
    exit 77
fi
: "${AZURACAST_ENV_FILE:=/var/db/azuracast/config/application.env}"
: "${AZURACAST_DATA_DIR:=/var/db/azuracast}"
export AZURACAST_ENV_FILE AZURACAST_DATA_DIR
exec /usr/local/bin/php /usr/local/share/azuracast/backend/bin/azuractl "$@"
