#!/bin/sh
# Read-only target inventory. No application code, SQL, installation or service action.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
case "${1:-}" in
 --help|-h) echo 'Read-only azuracast-test PostgreSQL application qualification preflight.'; exit 0;;
 --clean-environment) ;;
 '') exec /usr/bin/env -i PATH="$PATH" /bin/sh "$0" --clean-environment;;
 *) exit 64;;
esac
[ "$(/sbin/sysctl -n security.jail.jailed)" = 1 ] || { echo 'Run only inside the disposable jail.' >&2; exit 1; }
[ "$(/bin/hostname)" = azuracast-test.skydancerfamily.net ] || { echo 'Wrong target; no work performed.' >&2; exit 1; }
umask 077
evidence=$(/usr/bin/mktemp -d /var/tmp/m11-pg-app-preflight.XXXXXXXX)
record() {
 label=$1
 shift
 set +e
 "$@" >"$evidence/$label.txt" 2>&1
 result=$?
 set -e
 printf '%s\t%s\n' "$label" "$result" >>"$evidence/command-statuses.tsv"
}
printf '%s\n' 'Read-only PostgreSQL application qualification prerequisite inventory.' \
 'No installation, SQL/database connection, service changes, application execution or infrastructure access.' >"$evidence/scope.txt"
record timestamp /bin/date -u '+%Y-%m-%dT%H:%M:%SZ'
record system /usr/bin/uname -a
record jail /sbin/sysctl security.jail.jailed
record hostname /bin/hostname
record architecture /usr/bin/uname -m
record mounts /sbin/mount -p
record processes /bin/ps -axo pid,uid,comm
record ipc /sbin/sysctl kern.ipc.shmmax kern.ipc.shmall
record interfaces /sbin/ifconfig -a
if [ -x /usr/local/sbin/pkg ]; then
 record package-manager /usr/local/sbin/pkg -v
 record installed-identities /usr/local/sbin/pkg query -a '%n\t%v\t%o'
 record installed-options /usr/local/sbin/pkg query -a '%n\t%Ok\t%Ov'
else
 echo 'pkg is unavailable' >"$evidence/installed-identities.txt"
fi
missing=0
for tool in php initdb postgres pg_ctl psql pg_dump pg_restore pg_isready createdb createuser; do
 path=/usr/local/bin/$tool
 if [ -x "$path" ]; then
  record "$tool-sha256" /sbin/sha256 "$path"
  case "$tool" in php) record php-version "$path" -v; record php-modules "$path" -m; record php-ini "$path" --ini;;
   *) record "$tool-version" "$path" --version;;
  esac
 else
  printf '%s\n' "$path" >>"$evidence/missing-tools.txt"
  missing=$((missing+1))
 fi
done
for tool in php postgres; do
 if [ -x /usr/local/bin/$tool ]; then record "$tool-libraries" /usr/bin/ldd /usr/local/bin/$tool; fi
done
for path in /usr/local/lib/postgresql/llvmjit.so /usr/local/lib/postgresql/pgxs/src/Makefile.global \
 /usr/local/share/postgresql/extension /usr/local/share/icu /packages/m11 /packages/m11runtime2 \
 /var/db/postgres /var/db/postgres/data18 /var/db/azuracast /usr/local/etc/azuracast \
 /usr/local/share/azuracast; do
 if [ -e "$path" ] || [ -L "$path" ]; then
  /usr/bin/stat -f '%N|%HT|%u|%g|%Lp' "$path" >>"$evidence/known-path-metadata.txt"
 else printf '%s|absent\n' "$path" >>"$evidence/known-path-metadata.txt"; fi
done
if [ -r /usr/local/lib/postgresql/pgxs/src/Makefile.global ]; then
 record pg-build-configuration /usr/bin/grep -E '^(configure_args|CC|CFLAGS|with_llvm|LLVM_CONFIG|PKGLIBDIR|sharedir|bindir) *=' /usr/local/lib/postgresql/pgxs/src/Makefile.global
fi
printf 'preflight_completed=true\nmissing_tools=%s\napplication_tests=NOT_RUN\ncompatibility_qualified=false\n' "$missing" >"$evidence/result.txt"
archive=$evidence.tar.gz
/usr/bin/tar -czf "$archive" -C /var/tmp "${evidence##*/}"
/bin/chmod 0600 "$archive"
printf 'Evidence directory: %s\nEvidence archive: %s\n' "$evidence" "$archive"
/sbin/sha256 "$archive"
echo 'Return a readable copy through the existing administrator evidence handoff; preserve root originals.'
