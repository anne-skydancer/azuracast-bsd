#!/bin/sh
# Administrator-only disposable-jail prerequisites. This is NOT the AzuraCast installer.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077

die() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
mode=${1:-preflight}
case "$mode" in
    --help|-h)
        echo 'Usage: administrator.sh preflight|install-dependencies'
        echo 'Target: azuracast-test.skydancerfamily.net only. No application activation.'
        exit 0 ;;
    preflight|install-dependencies) [ "$#" -le 1 ] || die 'Unexpected arguments.' ;;
    *) die 'Choose preflight or install-dependencies explicitly.' ;;
esac

# Do these before any mkdir, package invocation, write, extraction or service operation.
[ "$(/bin/hostname)" = azuracast-test.skydancerfamily.net ] || die 'Wrong hostname; run only inside azuracast-test.'
[ "$(/sbin/sysctl -n security.jail.jailed)" = 1 ] || die 'Not executing inside a jail.'
[ "$(/usr/bin/id -u)" = 0 ] || die 'Administrator execution is required inside the disposable jail.'
[ "$(/bin/freebsd-version -u)" = 15.1-RELEASE-p8 ] || die 'Unexpected FreeBSD userland; report the deviation.'
[ "$(/usr/bin/uname -m)" = amd64 ] || die 'Unexpected architecture.'

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
[ "$(/usr/bin/stat -f %u "$here")" = 0 ] || die 'Handoff directory must be administrator-owned.'
permissions=$(/usr/bin/stat -f %Lp "$here")
[ "$((0$permissions & 022))" -eq 0 ] || die 'Handoff directory must not be group/world writable.'
for input in administrator.sh packages.sha256 packages.list packages.identity package-closure.json; do
    [ -f "$here/$input" ] && [ ! -L "$here/$input" ] || die "Missing regular handoff file: $input"
    [ "$(/usr/bin/stat -f %u "$here/$input")" = 0 ] || die "Untrusted owner: $input"
    permissions=$(/usr/bin/stat -f %Lp "$here/$input")
    [ "$((0$permissions & 022))" -eq 0 ] || die "Untrusted permissions: $input"
done
[ "$(/sbin/sha256 -q "$here/packages.sha256")" = 2491701cc7ab86db0f992fb2ca66942c38a55984c9b40e36e87df549b4f85909 ] || die 'Handoff ledger checksum differs.'
[ "$(/sbin/sha256 -q "$here/packages.list")" = a8c3283c917d68cb31ab80c316788b85f692be36ffe44f8d83d47dcbee8ed9ff ] || die 'Package order checksum differs.'
[ "$(/sbin/sha256 -q "$here/packages.identity")" = 77f4bcb8447908bc09fd875fad9a61f51d379c7d5b04acfae9d41b6637ba48f8 ] || die 'Package identity checksum differs.'

repository=/packages/m11
[ -d "$repository/All" ] || die 'Read-only package repository is unavailable.'
[ ! -w "$repository" ] || die 'Repository appears writable; verify the administrator nullfs mount before continuing.'
resolved=$(/bin/realpath "$repository/All")
case "$resolved" in /packages/m11/*/All) ;; *) die 'Repository All link resolves outside the dedicated mount.' ;; esac

work=$(/usr/bin/mktemp -d /root/m11-cli-qualification.XXXXXXXX)
printf 'Evidence directory inside azuracast-test: %s\n' "$work"
log=$work/run.log
trap 'status=$?; printf "exit_status=%s\n" "$status" >> "$work/result.txt"; if [ "$status" -ne 0 ]; then printf "Failure retained in %s\n" "$work" >&2; fi' EXIT
record() {
    printf '\nCommand:' >> "$log"
    for argument do printf ' %s' "$argument" >> "$log"; done
    printf '\n' >> "$log"
    "$@" >> "$log" 2>&1 || die 'Recorded command failed; preserve the evidence directory.'
}
record /usr/bin/uname -a
record /bin/freebsd-version -u
record /sbin/sysctl net.inet.ip.portrange.reservedhigh
record /bin/df -k /root /usr/local /var/db
/sbin/mount -p > "$work/jail-mount-table.txt"
/bin/ps -axo pid,uid,comm > "$work/processes-before.txt"
/bin/ps -axo comm > "$work/commands-before.txt"
if /usr/bin/grep -Eq '(^|/)(postgres|postmaster|valkey-server|redis-server|nginx|php-fpm|icecast|sftpgo|centrifugo|azuracast-engine)( |$)' "$work/commands-before.txt"; then
    die 'Application/dependency service already running; report it without stopping it.'
fi
for service in icecast sftpgo azuracast; do
    enabled=$(/usr/sbin/sysrc -n "${service}_enable" 2>/dev/null || true)
    case "$enabled" in ''|NO|no|No|FALSE|false|0) ;; *) die "Existing enabled service: $service" ;; esac
done
for state in /var/db/azuracast /var/db/postgres/data18 /var/azuracast; do
    [ ! -e "$state" ] && [ ! -L "$state" ] || die "Existing application/database state requires review: $state"
done

count=0
while read -r digest filename extra; do
    [ -n "$digest" ] && [ -n "$filename" ] && [ -z "${extra:-}" ] || die 'Malformed package ledger.'
    [ "${#digest}" = 64 ] || die 'Invalid SHA-256 field.'
    case "$digest" in *[!0-9a-f]*) die 'Invalid SHA-256 characters.' ;; esac
    case "$filename" in *[!A-Za-z0-9_+.,-]*|.*) die 'Unsafe archive basename.' ;; esac
    case "$filename" in *.pkg) ;; *) die 'Unexpected package suffix.' ;; esac
    archive=$repository/All/$filename
    [ -f "$archive" ] || die "Missing archive: $filename"
    [ "$(/sbin/sha256 -q "$archive")" = "$digest" ] || die "Archive checksum mismatch: $filename"
    printf '%s %s\n' "$digest" "$filename" >> "$work/verified-archives.sha256"
    count=$((count + 1))
done < "$here/packages.sha256"
[ "$count" = 26 ] || die 'Unexpected runtime-closure package count.'
printf 'Verified %s archives: pkg plus runtime closure, not all 66 build packages.\n' "$count"

if [ "$mode" = preflight ]; then
    printf 'PREFLIGHT_ONLY: no packages installed; no application or database initialized.\n' > "$work/scope.txt"
    printf 'Preflight passed. Preserve host mount/IPC evidence and %s.\n' "$work"
    exit 0
fi

# Copy and reverify the COMPLETE closure before executing even the package bootstrap tool.
mkdir "$work/packages" "$work/empty-repositories" "$work/cache"
while read -r digest filename; do
    /bin/cp "$repository/All/$filename" "$work/packages/$filename"
    [ "$(/sbin/sha256 -q "$work/packages/$filename")" = "$digest" ] || die 'Staged archive verification failed.'
done < "$here/packages.sha256"
/usr/bin/tar -xOf "$work/packages/pkg-2.9.4.pkg" /usr/local/sbin/pkg-static > "$work/pkg-static"
[ "$(/sbin/sha256 -q "$work/pkg-static")" = eb1847c865ec77d43775f571603375d4c6b484781287143b53b11aed03002aa5 ] || die 'Bootstrap package-manager binary checksum differs.'
/bin/chmod 0500 "$work/pkg-static"
cat > "$work/pkg.conf" <<EOF
PKG_DBDIR: "/var/db/pkg";
PKG_CACHEDIR: "$work/cache";
REPO_AUTOUPDATE: false;
HANDLE_RC_SCRIPTS: false;
ASSUME_ALWAYS_YES: false;
PKG_ENABLE_PLUGINS: false;
EOF
pkg_local() {
    /usr/bin/env -i PATH="$PATH" "$work/pkg-static" -C "$work/pkg.conf" -R "$work/empty-repositories" "$@"
}
pkg_local -v > "$work/package-manager-version.txt"
pkg_local -N query -a '%n|%v|%o' > "$work/packages-before.txt" 2> "$work/pkg-before-diagnostic.txt" || {
    [ ! -s /var/db/pkg/local.sqlite ] || die 'Existing package database could not be inspected.'
}
if /usr/bin/grep -Eq '^azuracast(-bsd)?[|]' "$work/packages-before.txt"; then
    die 'An application package is already installed; review installation state before using a prerequisite-only batch.'
fi
while IFS='|' read -r name version origin; do
    existing=$(/usr/bin/awk -F '|' -v name="$name" '$1 == name {print $2 "|" $3}' "$work/packages-before.txt")
    if [ -n "$existing" ] && [ "$existing" != "$version|$origin" ]; then
        [ "$name" = pkg ] || die "Preexisting runtime package version/origin differs: $name"
        printf 'The disposable jail package manager will be updated to pinned pkg-2.9.4.\n'
    fi
done < "$here/packages.identity"

printf 'Installing only the verified offline dependency closure; package hooks remain enabled.\n'
while IFS='|' read -r name version origin; do
    filename=$name-$version.pkg
    if /usr/bin/grep -Fqx "$name|$version|$origin" "$work/packages-before.txt"; then
        printf 'Retaining matching installed package %s\n' "$filename"
        continue
    fi
    printf 'Installing %s\n' "$filename"
    pkg_local add "$work/packages/$filename" >> "$log" 2>&1 || die "Package installation failed: $filename"
done < "$here/packages.identity"
pkg_local query -a '%n|%v|%o' > "$work/packages-after.txt"
while IFS='|' read -r name version origin; do
    installed=$(/usr/bin/awk -F '|' -v name="$name" '$1 == name {print $2 "|" $3}' "$work/packages-after.txt")
    [ "$installed" = "$version|$origin" ] || die "Installed identity differs: $name"
done < "$here/packages.identity"
pkg_local check -d -a < /dev/null >> "$log" 2>&1 || die 'Installed dependency check failed.'
pkg_local check -s -a < /dev/null >> "$log" 2>&1 || die 'Installed file checksum check failed.'
for service in icecast sftpgo azuracast; do
    enabled=$(/usr/sbin/sysrc -n "${service}_enable" 2>/dev/null || true)
    case "$enabled" in ''|NO|no|No|FALSE|false|0) ;; *) die "Unexpected enabled service after installation: $service" ;; esac
done
/bin/ps -axo pid,uid,comm > "$work/processes-after.txt"
/bin/ps -axo comm > "$work/commands-after.txt"
if /usr/bin/grep -Eq '(^|/)(postgres|postmaster|valkey-server|redis-server|nginx|php-fpm|icecast|sftpgo|centrifugo|azuracast-engine)( |$)' "$work/commands-after.txt"; then
    die 'Unexpected application service after dependency installation; report without stopping it.'
fi
record /usr/bin/id sftpgo
printf 'DEPENDENCY_PREREQUISITES_ONLY: stop before application installation or activation.\n' > "$work/scope.txt"
printf 'Dependency prerequisite batch passed. STOP HERE. Evidence: %s\n' "$work"
printf 'No complete installed AzuraCast CLI/bootstrap or application package is supplied by this batch.\n'
