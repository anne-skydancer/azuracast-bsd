#!/bin/sh
# Explicit administrator batch in the disposable target only; no rc service actions.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
die() { echo "$*" >&2; exit 1; }
case "${1:-}" in --help|-h) echo 'Administrator-only offline candidate installation and initial application compatibility phase.'; exit 0;; run) [ "$#" = 1 ] || exit 64;; *) die 'Select run explicitly after reviewing the handoff.';; esac
[ "$(id -u)" = 0 ] || die 'Administrator execution is required.'
[ "$(sysctl -n security.jail.jailed)" = 1 ] && [ "$(hostname)" = azuracast-test.skydancerfamily.net ] || die 'Wrong target.'
[ "$(sha256 -q /usr/local/sbin/pkg-static)" = eb1847c865ec77d43775f571603375d4c6b484781287143b53b11aed03002aa5 ] || die 'Installed package manager differs from the accepted prerequisite.'
umask 077
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
[ "$(stat -f %u "$here")" = 0 ] || die 'Use a root-owned frozen input directory.'
[ -z "$(find "$here" \( ! -user root -o -perm -022 \) -print)" ] || die 'Input ownership/modes are unsafe.'
for path in /var/db/postgres /var/db/azuracast /usr/local/share/azuracast /usr/local/etc/azuracast; do
 [ ! -e "$path" ] && [ ! -L "$path" ] || die "Unexpected existing target data: $path; preserve and review it."
done
if pw usershow m11pgqual >/dev/null 2>&1 || pw groupshow m11pgqual >/dev/null 2>&1; then die 'Fixture account already exists; preserve and review any preceding attempt.'; fi
work=$(mktemp -d /var/tmp/m11-pg-app-batch.XXXXXXXX)
finish() {
 status=$?
 trap - EXIT HUP INT TERM
 if [ ! -e "$work/result.txt" ]; then printf 'batch_exit_status=%s\nphase=incomplete\n' "$status" >"$work/result.txt"; fi
 ps -axo pid,uid,comm >"$work/processes-final.txt"
 if tar -czf "$work.tar.gz" -C /var/tmp "${work##*/}"; then
  chmod 0600 "$work.tar.gz"
  sha256 "$work.tar.gz"
 else status=1; fi
 echo "Evidence: $work"
 echo 'Keep packages, fixture account and evidence for review; do not activate services or repeat this batch.'
 exit "$status"
}
trap finish EXIT
trap 'exit 130' HUP INT TERM
# The fixed fixture account needs traverse/read access to root-owned test inputs only.
chmod 0755 "$work"
mkdir "$work/cache" "$work/empty-repositories"
cat >"$work/pkg.conf" <<EOF
PKG_DBDIR: "/var/db/pkg";
PKG_CACHEDIR: "$work/cache";
REPO_AUTOUPDATE: false;
HANDLE_RC_SCRIPTS: false;
PKG_ENABLE_PLUGINS: false;
EOF
pkg_local() { /usr/bin/env -i PATH="$PATH" /usr/local/sbin/pkg-static -C "$work/pkg.conf" -R "$work/empty-repositories" "$@"; }
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-before.txt"
cmp -s "$work/installed-before.txt" "$here/expected-before.identity" || die 'Installed inventory changed since preflight; preserve and review before proceeding.'
while read -r digest filename; do
 [ "$(sha256 -q "$here/packages/$filename")" = "$digest" ] || die "Package hash mismatch: $filename"
done <"$here/candidate-packages.sha256"
pkg_local check -d -a >"$work/precheck.log" 2>&1
pkg_local check -s -a >>"$work/precheck.log" 2>&1
ps -axo pid,uid,comm >"$work/processes-before.txt"
set +e
(
 set -eu
 # Force exact candidate archives even where old and new names/versions coincide.
 # Runtime package hooks remain enabled; rc handling and repository access do not.
 while read -r filename; do pkg_local add -f "$here/packages/$filename"; done <"$here/install-order.txt"
 pkg_local check -d -a
 pkg_local check -s -a
) >"$work/installation.log" 2>&1
result=$?
set -e
if [ "$result" != 0 ]; then
 printf 'installation_exit_status=%s\napplication_tests=NOT_RUN\n' "$result" >"$work/result.txt"
 echo "Installation failed. Evidence: $work. Preserve state; do not rerun or remove it blindly."
 exit "$result"
fi
pkg_local query -a '%n|%v|%o' | sort >"$work/installed-after.txt"
cmp -s "$work/installed-after.txt" "$here/expected-after.identity" || die 'Unexpected final installed package inventory.'
pkg_local query -a '%n|%Ok|%Ov' >"$work/installed-options.txt"
while IFS='|' read -r name version origin; do
 grep -Fqx "$name|$version|$origin" "$work/installed-after.txt" || die "Installed identity mismatch: $name"
done <"$here/candidate.identity"
/usr/local/bin/php -v >"$work/php-version.txt"
/usr/local/bin/php -m >"$work/php-modules.txt"
/usr/local/bin/php --ini >"$work/php-ini.txt"
/usr/local/bin/postgres --version >"$work/postgres-version.txt"
ldd /usr/local/bin/postgres >"$work/postgres-libraries.txt"
[ ! -e /usr/local/lib/postgresql/llvmjit.so ] || die 'Unexpected installed JIT provider.'
pw groupadd m11pgqual
pw useradd m11pgqual -g m11pgqual -d "$work/home" -s /usr/sbin/nologin -w no
install -d -o m11pgqual -g m11pgqual -m 0700 "$work/home"
set +e
/usr/bin/env -i PATH="$PATH" M11_INPUTS="$here" M11_HOME="$work/home" \
 /usr/bin/su -m m11pgqual -c 'exec /bin/sh -s' <<'RUN' >"$work/application-driver.log" 2>&1
exec /usr/bin/env -i PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin \
 HOME="$M11_HOME" /bin/sh "$M11_INPUTS/run-installed.sh" "$M11_INPUTS" "$M11_HOME"
RUN
result=$?
set -e
ps -axo pid,uid,comm >"$work/processes-after.txt"
printf 'initial_application_phase_exit_status=%s\ncomplete_native_bootstrap=NOT_QUALIFIED\nqueue_feedback_reconciliation_phase=NOT_RUN\n' "$result" >"$work/result.txt"
exit "$result"
