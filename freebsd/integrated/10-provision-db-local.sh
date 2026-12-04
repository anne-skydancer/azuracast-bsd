#!/bin/sh
# Administrator-only, first-time integrated PostgreSQL provisioning.
# Never run by the unprivileged qualification suite. Existing databases are not migrated.
set -eu
[ "$(id -u)" = 0 ] || { echo "Administrator setup is required." >&2; exit 1; }
: "${AZURACAST_DB_NAME:=azuracast}"
: "${AZURACAST_DB_USER:=azuracast}"
: "${AZURACAST_DB_PASSWORD:?Set a database password through the environment}"
: "${POSTGRES_PORT:=5432}"
case "$POSTGRES_PORT" in *[!0-9]*|'') echo "Invalid PostgreSQL port" >&2; exit 1;; esac
[ "$POSTGRES_PORT" -ge 1 ] && [ "$POSTGRES_PORT" -le 65535 ] || exit 1
export AZURACAST_DB_NAME AZURACAST_DB_USER AZURACAST_DB_PASSWORD
# FreeBSD postgresql18-server's native rc defaults. No external pool is required.
: "${POSTGRES_DATA:=/var/db/postgres/data18}"
case "$POSTGRES_DATA" in /*) :;; *) echo "POSTGRES_DATA must be absolute" >&2; exit 1;; esac
[ ! -e "$POSTGRES_DATA/PG_VERSION" ] || {
    echo "Existing PostgreSQL cluster: provision explicitly after reviewing its configuration; refusing automatic changes." >&2
    exit 1
}
sysrc postgresql_enable=YES postgresql_data="$POSTGRES_DATA"
service postgresql initdb
cat >> "$POSTGRES_DATA/postgresql.conf" <<EOF
# AzuraCast integrated jail: local connections only.
listen_addresses = '127.0.0.1'
port = $POSTGRES_PORT
password_encryption = 'scram-sha-256'
EOF
cat > "$POSTGRES_DATA/pg_hba.conf" <<'EOF'
local all all peer
host all all 127.0.0.1/32 scram-sha-256
EOF
chown postgres:postgres "$POSTGRES_DATA/pg_hba.conf"
chmod 600 "$POSTGRES_DATA/pg_hba.conf"
service postgresql start
export PGHOST=/tmp PGPORT="$POSTGRES_PORT"
# psql obtains secret values from the inherited environment. format quotes literals
# and identifiers; no password is interpolated into shell commands or SQL text.
su -m postgres -c '/usr/local/bin/psql -X --set=ON_ERROR_STOP=1 --username=postgres --dbname=postgres' <<'SQL'
\getenv db_name AZURACAST_DB_NAME
\getenv db_user AZURACAST_DB_USER
\getenv db_password AZURACAST_DB_PASSWORD
SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD %L', :'db_user', :'db_password') \gexec
SELECT format('CREATE DATABASE %I OWNER %I ENCODING %L TEMPLATE template0', :'db_name', :'db_user', 'UTF8') \gexec
SQL
echo 'PostgreSQL application role and empty database created; run application migrations before startup.'
