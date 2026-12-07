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
run=$(mktemp -d "$home/workflow.XXXXXXXX")
mkdir "$run/socket" "$run/temp" "$run/temp-recovery" "$run/uploads" "$run/data" "$run/recovery-socket"
export HOME="$home" PGHOST="$run/socket" PGPORT=15432 PGUSER=m11_pg_owner
export POSTGRES_HOST="$PGHOST" POSTGRES_PORT="$PGPORT" POSTGRES_USER=app_qualification POSTGRES_PASSWORD=''
export APPLICATION_ENV=development ENABLE_REDIS=false AZURACAST_DATA_DIR="$run/data"
export PGOPTIONS='-c statement_timeout=30000 -c lock_timeout=5000'
export COMPOSER_VENDOR_DIR="$inputs/application/vendor"
active=$run/cluster
started=no
cleanup() {
 result=$?
 trap - EXIT HUP INT TERM
 stop=0
 if [ "$started" = yes ]; then pg_ctl -D "$active" -m fast -w -t 30 stop >>"$run/shutdown.log" 2>&1 || stop=$?; fi
 set +e
 pg_ctl -D "$active" status >>"$run/shutdown.log" 2>&1
 status=$?
 set -e
 if [ "$started" = yes ] && { [ "$stop" != 0 ] || [ "$status" != 3 ] || [ -e "$active/postmaster.pid" ]; }; then result=1; fi
 printf 'workflow_exit_status=%s\nshutdown_exit_status=%s\npost_shutdown_status=%s\n' "$result" "$stop" "$status" >"$run/result.txt"
 echo "Unprivileged workflow evidence: $run"
 exit "$result"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
initdb -D "$active" -U m11_pg_owner --encoding=UTF8 --locale=C --auth-local=trust --auth-host=reject >"$run/initdb.log" 2>&1
cat >>"$active/postgresql.conf" <<EOF
listen_addresses = ''
unix_socket_directories = '$run/socket'
port = 15432
logging_collector = off
log_destination = 'stderr'
EOF
started=yes
pg_ctl -D "$active" -l "$run/server.log" -w -t 30 start >"$run/startup.log" 2>&1
psql -X -v ON_ERROR_STOP=1 -d postgres -c 'CREATE ROLE app_qualification LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE' >"$run/create-role.log" 2>&1
createdb -O app_qualification m11_workflow >>"$run/create-role.log" 2>&1
createdb -O app_qualification m11_incomplete >>"$run/create-role.log" 2>&1
export POSTGRES_DB=m11_workflow
/usr/bin/timeout 180 php "$inputs/workflows-v2.php" "$inputs/application" "$run" workflow >"$run/application.log" 2>&1
php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-ready.json" 2>&1
if POSTGRES_USER=m11_nonexistent_role php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-wrong-role.json" 2>&1; then echo 'Wrong-role probe unexpectedly succeeded'; exit 1; fi
if POSTGRES_DB=m11_incomplete php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-incomplete-schema.json" 2>&1; then echo 'Incomplete-schema probe unexpectedly succeeded'; exit 1; fi
pg_ctl -D "$active" -m fast -w -t 30 stop >"$run/outage-stop.log" 2>&1
started=no
if php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-offline.json" 2>&1; then echo 'Offline probe unexpectedly succeeded'; exit 1; fi
started=yes
pg_ctl -D "$active" -l "$run/server.log" -w -t 30 start >"$run/outage-restart.log" 2>&1
php "$inputs/application/backend/bin/azuractl" probe -s postgresql >"$run/probe-recovered.json" 2>&1
/usr/bin/timeout 30 php "$inputs/workflows-v2.php" "$inputs/application" "$run" verify >"$run/restart-verification.log" 2>&1
pg_ctl -D "$active" -m fast -w -t 30 stop >"$run/workflow-stop.log" 2>&1
started=no
set +e
pg_ctl -D "$active" status >>"$run/workflow-stop.log" 2>&1
status=$?
set -e
[ "$status" = 3 ] && [ ! -e "$active/postmaster.pid" ] || exit 1
# Recover a COPY of the actual prior failed setup checkpoint; preserve the original.
original=$home/run.Jr2fQsjj/cluster
[ -d "$original" ] && [ ! -L "$original" ] && [ ! -e "$original/postmaster.pid" ] || exit 1
[ -z "$(find "$original" -type l -print)" ] || exit 1
find "$original" -type f -exec sha256 -r {} + >"$run/checkpoint-before.unsorted"
sort "$run/checkpoint-before.unsorted" >"$run/checkpoint-before.sha256"
cp -Rp "$original" "$run/recovered-cluster"
active=$run/recovered-cluster
# Discard only the COPY's stale runtime arguments before starting its new instance.
rm -f "$active/postmaster.opts"
cat >>"$active/postgresql.conf" <<EOF
data_directory = '$active'
unix_socket_directories = '$run/recovery-socket'
port = 15432
EOF
export PGHOST="$run/recovery-socket" POSTGRES_HOST="$run/recovery-socket" POSTGRES_DB=m11_upgrade
started=yes
pg_ctl -D "$active" -l "$run/recovery-server.log" -w -t 30 start >"$run/recovery-startup.log" 2>&1
[ "$(psql -X -At -d postgres -c 'SHOW data_directory')" = "$active" ] || exit 1
/usr/bin/timeout 180 php "$inputs/workflows-v2.php" "$inputs/application" "$run" recover >"$run/setup-recovery.log" 2>&1
find "$original" -type f -exec sha256 -r {} + >"$run/checkpoint-after.unsorted"
sort "$run/checkpoint-after.unsorted" >"$run/checkpoint-after.sha256"
cmp -s "$run/checkpoint-before.sha256" "$run/checkpoint-after.sha256"
echo 'PASS original failed checkpoint files preserved byte-for-byte' >"$run/checkpoint-preservation.txt"
