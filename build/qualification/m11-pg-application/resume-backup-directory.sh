#!/bin/sh
# Reviewed fixture-layout repair and fresh test invocation; no package installation.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
die() { echo "$*" >&2; exit 1; }
case "${1:-}" in --help|-h) echo 'Administrator-only standard backup prerequisite and installed upgrade-only resume.'; exit 0;; run) [ "$#" = 1 ] || exit 64;; *) die 'Select run explicitly.';; esac
[ "$(id -u)" = 0 ] || die 'Administrator execution is required.'
[ "$(sysctl -n security.jail.jailed)" = 1 ] && [ "$(hostname)" = azuracast-test.skydancerfamily.net ] || die 'Wrong target.'
inputs=/var/tmp/m11-pg-app-inputs.cd34cAdD/m11-pg-app-batch-v1
home=/var/tmp/m11-pg-app-batch.cgyGIP6C/home
[ -d "$inputs" ] && [ ! -L "$inputs" ] && [ "$(stat -f %u "$inputs")" = 0 ] || die 'Original frozen input directory is unavailable.'
[ -d "$home" ] && [ ! -L "$home" ] || die 'Original private fixture home is unavailable.'
uid=$(id -u m11pgqual)
[ "$uid" != 0 ] && [ "$(stat -f %u "$home")" = "$uid" ] && [ "$(stat -f %Lp "$home")" = 700 ] || die 'Fixture identity/home differs.'
[ ! -e "$home/run.ZcqSZNkz/cluster/postmaster.pid" ] || die 'Prior cluster has a PID file; preserve and inspect it.'
[ "$(sha256 -q /usr/local/sbin/pkg-static)" = eb1847c865ec77d43775f571603375d4c6b484781287143b53b11aed03002aa5 ] || die 'Package manager differs.'
[ "$(sha256 -q "$inputs/run-installed.sh")" = b197a4270f08d85f9ce5a795d8b782d8c422b69642e7985d921d788f7b9613b7 ] || die 'Original runner differs.'
[ "$(sha256 -q "$inputs/compatibility.php")" = ee6b69d720afff7a19e37a97eaa040f115e54f2330c167d87d255b04e5e286ae ] || die 'Original PHP assertions differ.'
[ "$(sha256 -q "$inputs/application/backend/src/AppFactory.php")" = 70426068f956da3afa5ec8d6d1b4bc0646fa7718b7822d32b912d2dec6b8c287 ] || die 'Application factory differs.'
[ "$(sha256 -q "$inputs/application/backend/src/Plugins.php")" = e38cd8424b99a0b86ea7b35a26a094ee362708581ba4375a427f9af35bc5643f ] || die 'Plugin loader differs.'
backup_owned=no
umask 077
work=$(mktemp -d /var/tmp/m11-pg-app-resume.XXXXXXXX)
finish() {
 status=$?
 trap - EXIT HUP INT TERM
 if [ ! -e "$work/result.txt" ]; then printf 'resume_exit_status=%s\nphase=incomplete\n' "$status" >"$work/result.txt"; fi
 ps -axo pid,uid,comm >"$work/processes-final.txt"
 if [ "$backup_owned" = yes ]; then
  set -- -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home -C /var/azuracast backups
 else
  set -- -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home
 fi
 if tar -czf "$work.tar.gz" "$@"; then
  chmod 0600 "$work.tar.gz"
  sha256 "$work.tar.gz"
 else status=1; fi
 echo "Evidence: $work"
 echo 'Keep all earlier runs, installed packages and fixture account for review.'
 exit "$status"
}
trap finish EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/empty-repositories" "$work/cache"
cat >"$work/pkg.conf" <<EOF
PKG_CACHEDIR: "$work/cache";
REPO_AUTOUPDATE: false;
HANDLE_RC_SCRIPTS: false;
PKG_ENABLE_PLUGINS: false;
EOF
pkg_local() { /usr/bin/env -i PATH="$PATH" /usr/local/sbin/pkg-static -C "$work/pkg.conf" -R "$work/empty-repositories" "$@"; }
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-before.txt"
[ "$(sha256 -q "$work/installed-before.txt")" = 9160a705fb09780d56620926e35ef8493fce5bcad64b36c1e692e08a20a000ea ] || die 'Installed candidate inventory differs.'
pkg_local check -d -a >"$work/package-checks.txt" 2>&1
pkg_local check -s -a >>"$work/package-checks.txt" 2>&1
plugins=$inputs/application/plugins
if [ -e "$plugins" ] || [ -L "$plugins" ]; then
 [ -d "$plugins" ] && [ ! -L "$plugins" ] && [ "$(stat -f %u "$plugins")" = 0 ] && [ "$(stat -f %Lp "$plugins")" = 755 ] || die 'Unexpected plugin path; preserve and review it.'
 [ -z "$(find "$plugins" -mindepth 1 ! -name .gitkeep -print)" ] || die 'Unexpected plugin contents; preserve and review them.'
else
 install -d -o root -g wheel -m 0755 "$plugins"
fi
if [ -e "$plugins/.gitkeep" ] || [ -L "$plugins/.gitkeep" ]; then
 [ -f "$plugins/.gitkeep" ] && [ ! -L "$plugins/.gitkeep" ] && [ ! -s "$plugins/.gitkeep" ] || die 'Unexpected placeholder.'
else
 install -o root -g wheel -m 0644 /dev/null "$plugins/.gitkeep"
fi
printf 'Restored exact empty plugins/.gitkeep from source2e531489a26d. No application code or assertion changed.\n' >"$work/layout-repair.txt"
sha256 "$plugins/.gitkeep" >>"$work/layout-repair.txt"
# The existing migration command writes its recovery dump to this standard path.
# Prepare only this disposable fixture directory; never chown existing data.
if [ -e /var/azuracast ] || [ -L /var/azuracast ]; then
 [ -d /var/azuracast ] && [ ! -L /var/azuracast ] && [ "$(stat -f %u /var/azuracast)" = 0 ] && [ "$(stat -f %Lp /var/azuracast)" = 755 ] || die 'Unexpected application parent; preserve and review it.'
else
 install -d -o root -g wheel -m 0755 /var/azuracast
fi
if [ -e /var/azuracast/backups ] || [ -L /var/azuracast/backups ]; then
 [ -d /var/azuracast/backups ] && [ ! -L /var/azuracast/backups ] && [ "$(stat -f %u /var/azuracast/backups)" = "$uid" ] && [ "$(stat -f %Lp /var/azuracast/backups)" = 700 ] || die 'Unexpected backup directory; preserve and review it.'
 [ -z "$(find /var/azuracast/backups -mindepth 1 -print)" ] || die 'Existing backup data must be reviewed, never overwritten or restored blindly.'
else
 install -d -o m11pgqual -g m11pgqual -m 0700 /var/azuracast/backups
fi
backup_owned=yes
stat -f '%N|%u|%g|%Lp' /var/azuracast /var/azuracast/backups >"$work/backup-prerequisite.txt"

# Keep original runner and assertions intact; use a fixed upgrade-only selection.
if [ -e "$inputs/run-upgrade-installed.sh" ] || [ -L "$inputs/run-upgrade-installed.sh" ]; then
 [ -f "$inputs/run-upgrade-installed.sh" ] && [ ! -L "$inputs/run-upgrade-installed.sh" ] && [ "$(sha256 -q "$inputs/run-upgrade-installed.sh")" = 90f67107f97a018da2ba8d19f7e0e40d293e78f813254e03a59d3b26e90abe2d ] || die 'Unexpected existing upgrade runner.'
else
 install -o root -g wheel -m 0644 /dev/null "$inputs/run-upgrade-installed.sh"
 cat >"$inputs/run-upgrade-installed.sh" <<'UPGRADE_DRIVER'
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
for mode in upgrade; do
 createdb -O app_qualification "m11_$mode" >>"$run/create-role.log" 2>&1
 POSTGRES_DB="m11_$mode" /usr/bin/timeout 180 /usr/local/bin/php "$inputs/compatibility.php" "$inputs/application" "$run" "$mode" >"$run/$mode/application.log" 2>&1
done
UPGRADE_DRIVER
fi
[ "$(sha256 -q "$inputs/run-upgrade-installed.sh")" = 90f67107f97a018da2ba8d19f7e0e40d293e78f813254e03a59d3b26e90abe2d ] || die 'Upgrade runner hash mismatch.'

ps -axo pid,uid,comm >"$work/processes-before.txt"
set +e
/usr/bin/env -i PATH="$PATH" M11_INPUTS="$inputs" M11_HOME="$home" \
 /usr/bin/su -m m11pgqual -c 'exec /bin/sh -s' <<'RUN' >"$work/application-driver.log" 2>&1
exec /usr/bin/env -i PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin \
 HOME="$M11_HOME" /bin/sh "$M11_INPUTS/run-upgrade-installed.sh" "$M11_INPUTS" "$M11_HOME"
RUN
result=$?
set -e
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-after.txt"
cmp -s "$work/installed-before.txt" "$work/installed-after.txt" || die 'Installed inventory unexpectedly changed.'
printf 'upgrade_application_phase_exit_status=%s\ncomplete_native_bootstrap=NOT_QUALIFIED\nqueue_feedback_reconciliation_phase=NOT_RUN\n' "$result" >"$work/result.txt"
exit "$result"
