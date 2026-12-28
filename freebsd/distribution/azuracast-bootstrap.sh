#!/bin/sh
# Explicit administrator command, never an rc startup hook or an application privilege broker.
# No packages are installed here. Fixed local OS dependencies retain their native rc ownership.
set -eu
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export PATH
umask 077
[ "$(id -u)" -eq 0 ] && [ "$(id -ru)" -eq 0 ] || {
    echo 'Run this explicit installation command as an authorized OS administrator.' >&2; exit 77;
}
readonly_operation=no
for option in "$@"; do
    case "$option" in --status|--help|-h) readonly_operation=yes;; esac
    case "$option" in --defaults|--reinstall|--status|--no-interaction|--help|-h) ;;
        *) echo 'Unsupported bootstrap option.' >&2; exit 64;; esac
done
code=/usr/local/share/azuracast
data=/var/db/azuracast
config=$data/config/application.env
pgdata=/var/db/postgres/data18
pgsocket=/var/db/postgres/azuracast-socket
managed=/usr/local/etc/azuracast/postgresql-managed
cacheconfig=/usr/local/etc/azuracast/valkey.conf
account=azuracast

# Only immutable installed code is selected by this administrator entry point.
for path in /usr/local/sbin /usr/local/sbin/azuracast-bootstrap /usr/local/share /usr/local/share/azuracast "$code/backend" "$code/backend/bin" \
    "$code/backend/bin/bootstrap" "$code/freebsd/distribution/bootstrap-user.sh" "$code/freebsd" "$code/freebsd/distribution" \
    "$code/freebsd/distribution/postgresql-provision.php" "$code/freebsd/distribution/process-identity.php"; do
    [ ! -L "$path" ] && [ "$(stat -f %u "$path")" -eq 0 ] || {
        echo 'Installed bootstrap code must be administrator-owned and not linked.' >&2; exit 77;
    }
    mode=$(stat -f %OLp "$path")
    [ $((0$mode & 0022)) -eq 0 ] || { echo 'Installed bootstrap code is writable by other identities.' >&2; exit 77; }
done
if [ "${AZURACAST_BOOTSTRAP_LOCK:-}" != held ]; then
    exec /usr/bin/env AZURACAST_BOOTSTRAP_LOCK=held /usr/bin/lockf -k -t 0 \
        /var/run/azuracast-bootstrap.lock /bin/sh /usr/local/sbin/azuracast-bootstrap "$@"
fi
if [ -e "$pgdata" ] && [ ! -f "$config" ] && [ "$readonly_operation" = no ]; then
    echo 'Existing PostgreSQL data with missing application configuration: restore configuration before retrying.' >&2
    exit 1
fi
id "$account" >/dev/null 2>&1 || { echo 'The application package service account is missing.' >&2; exit 1; }
[ "$(id -u "$account")" -ne 0 ] || exit 77
[ ! -L "$data" ] || { echo 'Linked application data roots are not supported.' >&2; exit 1; }
if [ ! -e "$data" ]; then install -d -o "$account" -g "$account" -m 0700 "$data"; fi
[ -d "$data" ] && [ "$(stat -f %u "$data")" -eq "$(id -u "$account")" ] || {
    echo 'Existing application data ownership requires administrator review; it was not changed.' >&2; exit 1;
}
mode=$(stat -f %OLp "$data")
[ $((0$mode & 0022)) -eq 0 ] || { echo 'Application data root must not be writable by other identities.' >&2; exit 77; }

application()
{
    # No inherited PHP configuration, database credentials, shell fragments or user-selected code paths.
    /usr/bin/env -i PATH="$PATH" HOME="$data" \
        AZURACAST_ENV_FILE="$config" AZURACAST_DATA_DIR="$data" AZURACAST_POSTGRES_DATA="$pgdata" \
        AZURACAST_BOOTSTRAP_FLAGS="$*" \
        AZURACAST_HTTP_PORT="${AZURACAST_HTTP_PORT-80}" AZURACAST_HTTPS_PORT="${AZURACAST_HTTPS_PORT-443}" \
        AZURACAST_SFTP_PORT="${AZURACAST_SFTP_PORT-2022}" \
        AZURACAST_SFTP_IDLE_TIMEOUT="${AZURACAST_SFTP_IDLE_TIMEOUT-15}" \
        AUTO_ASSIGN_PORT_MIN="${AUTO_ASSIGN_PORT_MIN-8000}" AUTO_ASSIGN_PORT_MAX="${AUTO_ASSIGN_PORT_MAX-8499}" \
        NGINX_BLOCK_BOTS="${NGINX_BLOCK_BOTS-false}" \
        NATIVE_TLS_CERTIFICATE="${NATIVE_TLS_CERTIFICATE-}" NATIVE_TLS_PRIVATE_KEY="${NATIVE_TLS_PRIVATE_KEY-}" \
        /usr/bin/su -m "$account" -c 'exec /bin/sh /usr/local/share/azuracast/freebsd/distribution/bootstrap-user.sh'
}

set +e
application "$@"
result=$?
set -e
if [ "$result" -ne 75 ]; then
    if [ "$result" -eq 0 ] && [ "$readonly_operation" = no ]; then sysrc azuracast_enable=YES; fi
    exit "$result"
fi

# Reconcile only the dedicated local installation. Never adopt or overwrite an unknown existing cluster.
install -d -o root -g wheel -m 0755 /usr/local/etc/azuracast
if [ ! -e "$managed" ]; then
    [ ! -e "$pgdata" ] || {
        echo 'An existing PostgreSQL cluster needs explicit ownership/configuration review; nothing was reinitialized.' >&2; exit 1;
    }
    printf '%s\n' 'AzuraCast native PostgreSQL 18; loopback:5432; data18; v1' > "$managed"
fi
[ ! -L "$managed" ] && [ "$(stat -f %u "$managed")" -eq 0 ] || exit 77
grep -qx 'AzuraCast native PostgreSQL 18; loopback:5432; data18; v1' "$managed" || exit 1
[ ! -L "$pgdata" ] && [ ! -L "$pgsocket" ] || exit 77
install -d -o postgres -g postgres -m 0700 "$pgsocket"
sysrc postgresql_enable=YES postgresql_data="$pgdata" postgresql_user=postgres
if [ ! -f "$pgdata/PG_VERSION" ]; then
    # An interrupted initdb with files is retained for review; do not erase or retry over it.
    [ ! -d "$pgdata" ] || [ -z "$(ls -A "$pgdata")" ] || {
        echo 'Incomplete PostgreSQL initialization is retained for explicit recovery.' >&2; exit 1;
    }
    service postgresql initdb
fi
[ "$(cat "$pgdata/PG_VERSION")" = 18 ] || { echo 'Unexpected PostgreSQL major version.' >&2; exit 1; }
if [ ! -f "$pgdata/azuracast-configured" ]; then
    service postgresql onestatus >/dev/null 2>&1 && {
        echo 'Refusing to rewrite configuration while PostgreSQL is running.' >&2; exit 1;
    }
    cat >> "$pgdata/postgresql.conf" <<'POSTGRESQL'
# AzuraCast dedicated local installation; root bootstrap v1.
listen_addresses = '127.0.0.1'
port = 5432
password_encryption = 'scram-sha-256'
unix_socket_directories = '/var/db/postgres/azuracast-socket'
unix_socket_permissions = 0700
POSTGRESQL
    cat > "$pgdata/pg_hba.conf" <<'HBA'
local all postgres peer
host all azuracast 127.0.0.1/32 scram-sha-256
HBA
    chown postgres:postgres "$pgdata/pg_hba.conf"
    chmod 0600 "$pgdata/pg_hba.conf"
    printf '%s\n' v1 > "$pgdata/azuracast-configured"
fi
service postgresql onestatus >/dev/null 2>&1 || service postgresql start

[ ! -L "$cacheconfig" ] || exit 77
if [ ! -e "$cacheconfig" ]; then
    if service valkey onestatus >/dev/null 2>&1; then
        echo 'A running unmanaged Valkey instance requires explicit review; it was not changed.' >&2; exit 1
    fi
    cat > "$cacheconfig" <<'VALKEY'
bind 127.0.0.1
protected-mode yes
port 6379
daemonize yes
pidfile /var/run/valkey/valkey.pid
dir /var/db/valkey
logfile /var/log/valkey/valkey.log
save ""
appendonly yes
appendfsync everysec
maxmemory 1gb
maxmemory-policy volatile-lfu
VALKEY
    chown root:valkey "$cacheconfig"
    chmod 0640 "$cacheconfig"
fi
install -d -o valkey -g valkey -m 0750 /var/run/valkey /var/db/valkey /var/log/valkey
sysrc valkey_enable=YES valkey_config="$cacheconfig"
service valkey onestatus >/dev/null 2>&1 || service valkey start

# The postgres-identity helper consumes bounded JSON data, not application code or shell syntax.
# Use a private root directory for the pipe handoff so the application's UID cannot replace it.
handoff=$(mktemp -d /var/tmp/azuracast-provision.XXXXXXXX)
trap 'rm -f "$handoff/input"; rmdir "$handoff"' EXIT HUP INT TERM
application --provisioning-input > "$handoff/input"
pguid=$(id -u postgres)
/usr/bin/env -i PATH="$PATH" HOME=/var/db/postgres EXPECTED_PG_UID="$pguid" \
    /usr/bin/su -m postgres -c 'exec /usr/local/bin/php -n -d extension=pdo.so -d extension=pdo_pgsql.so /usr/local/share/azuracast/freebsd/distribution/postgresql-provision.php "$EXPECTED_PG_UID" /var/db/postgres/azuracast-socket 5432' < "$handoff/input"

# Resume the same saved questionnaire and credentials. This is not a second implementation.
application --defaults
# Ordinary boot only observes dependencies and starts owned services; it never repeats bootstrap.
sysrc azuracast_enable=YES
