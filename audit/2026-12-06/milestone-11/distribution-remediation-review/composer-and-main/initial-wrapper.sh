#!/bin/sh
# Immutable installed entry point; application configuration is read by unprivileged PHP.
: "${AZURACAST_ENV_FILE:=/var/db/azuracast/config/application.env}"
: "${AZURACAST_DATA_DIR:=/var/db/azuracast}"
export AZURACAST_ENV_FILE AZURACAST_DATA_DIR
exec /usr/local/bin/php /usr/local/share/azuracast/backend/bin/azuractl "$@"
