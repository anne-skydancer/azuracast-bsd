#!/bin/sh
# Fixed administrator-to-service-identity entry. Flags are data from a closed vocabulary.
set -eu
set -f
set -- ${AZURACAST_BOOTSTRAP_FLAGS:-}
for option in "$@"; do
    case "$option" in --defaults|--reinstall|--status|--no-interaction|--help|-h|--provisioning-input) ;;
        *) echo 'Unsupported bootstrap option.' >&2; exit 64;; esac
done
exec /usr/local/bin/php /usr/local/share/azuracast/backend/bin/bootstrap "$@"
