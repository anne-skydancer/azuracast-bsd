#!/bin/sh
# Reviewed fixture-layout repair and fresh test invocation; no package installation.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
die() { echo "$*" >&2; exit 1; }
case "${1:-}" in --help|-h) echo 'Administrator-only reviewed plugins layout repair and installed test resume.'; exit 0;; run) [ "$#" = 1 ] || exit 64;; *) die 'Select run explicitly.';; esac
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
umask 077
work=$(mktemp -d /var/tmp/m11-pg-app-resume.XXXXXXXX)
finish() {
 status=$?
 trap - EXIT HUP INT TERM
 if [ ! -e "$work/result.txt" ]; then printf 'resume_exit_status=%s\nphase=incomplete\n' "$status" >"$work/result.txt"; fi
 ps -axo pid,uid,comm >"$work/processes-final.txt"
 if tar -czf "$work.tar.gz" -C /var/tmp "${work##*/}" m11-pg-app-batch.cgyGIP6C/home; then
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
ps -axo pid,uid,comm >"$work/processes-before.txt"
set +e
/usr/bin/env -i PATH="$PATH" M11_INPUTS="$inputs" M11_HOME="$home" \
 /usr/bin/su -m m11pgqual -c 'exec /bin/sh -s' <<'RUN' >"$work/application-driver.log" 2>&1
exec /usr/bin/env -i PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin \
 HOME="$M11_HOME" /bin/sh "$M11_INPUTS/run-installed.sh" "$M11_INPUTS" "$M11_HOME"
RUN
result=$?
set -e
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-after.txt"
cmp -s "$work/installed-before.txt" "$work/installed-after.txt" || die 'Installed inventory unexpectedly changed.'
printf 'initial_application_phase_exit_status=%s\ncomplete_native_bootstrap=NOT_QUALIFIED\nqueue_feedback_reconciliation_phase=NOT_RUN\n' "$result" >"$work/result.txt"
exit "$result"
