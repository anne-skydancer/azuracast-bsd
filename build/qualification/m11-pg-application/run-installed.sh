#!/bin/sh
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
[ "$(id -u)" != 0 ] && [ "$(id -un)" = m11pgqual ] || exit 1
[ "$(hostname)" = azuracast-test.skydancerfamily.net ] || exit 1
[ "$#" = 2 ] || exit 64
inputs=$1
home=$2
umask 077
run=$(mktemp -d "$home/run.XXXXXXXX")
mkdir "$run/socket" "$run/fresh" "$run/upgrade" "$run/fresh/temp" "$run/fresh/uploads" "$run/upgrade/temp" "$run/upgrade/uploads" "$run/data"
export PGHOST="$run/socket" PGPORT=15432 PGUSER=m11_pg_owner
export POSTGRES_HOST="$PGHOST" POSTGRES_PORT="$PGPORT" POSTGRES_USER=app_qualification POSTGRES_PASSWORD=''
export AZURACAST_DATA_DIR="$run/data" APPLICATION_ENV=development ENABLE_REDIS=false
export HOME="$home"
export PGOPTIONS='-c statement_timeout=30000 -c lock_timeout=5000'
started=no
cleanup() {
 result=$?
 trap - EXIT HUP INT TERM
 stop=0
 if [ "$started" = yes ]; then
  pg_ctl -D "$run/cluster" -m fast -w -t 30 stop >>"$run/shutdown.log" 2>&1 || stop=$?
 fi
 set +e
 pg_ctl -D "$run/cluster" status >>"$run/shutdown.log" 2>&1
 status=$?
 set -e
 if [ "$started" = yes ] && { [ "$stop" != 0 ] || [ "$status" != 3 ] || [ -e "$run/cluster/postmaster.pid" ]; }; then result=1; fi
 printf 'test_exit_status=%s\nshutdown_exit_status=%s\npost_shutdown_status=%s\n' "$result" "$stop" "$status" >"$run/result.txt"
 printf 'Unprivileged evidence: %s\n' "$run"
 exit "$result"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
initdb -D "$run/cluster" -U m11_pg_owner --encoding=UTF8 --locale=C --auth-local=trust --auth-host=reject >"$run/initdb.log" 2>&1
cat >>"$run/cluster/postgresql.conf" <<EOF
listen_addresses = ''
unix_socket_directories = '$run/socket'
port = 15432
logging_collector = off
log_destination = 'stderr'
EOF
started=yes
pg_ctl -D "$run/cluster" -l "$run/server.log" -w -t 30 start >"$run/startup.log" 2>&1
psql -X -v ON_ERROR_STOP=1 -d postgres -c 'CREATE ROLE app_qualification LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE' >"$run/create-role.log" 2>&1
for mode in fresh upgrade; do
 createdb -O app_qualification "m11_$mode" >>"$run/create-role.log" 2>&1
 POSTGRES_DB="m11_$mode" /usr/bin/timeout 180 /usr/local/bin/php "$inputs/compatibility.php" "$inputs/application" "$run" "$mode" >"$run/$mode/application.log" 2>&1
done
