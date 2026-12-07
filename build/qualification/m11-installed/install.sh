#!/bin/sh
# Administrator-controlled offline installation, only in the disposable qualification jail.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(id -u)" -eq 0 ] && [ "$(hostname)" = azuracast-test.skydancerfamily.net ] || exit 77
[ "$(sysctl -n security.jail.jailed)" = 1 ] || exit 77
inputs=$1
case "$inputs" in /var/tmp/m11-installed-inputs.*) ;; *) exit 64;; esac
[ ! -e /var/db/postgres/data18 ] && [ ! -L /var/db/postgres/data18 ] || {
    echo 'Existing default PostgreSQL data: preserve it and stop for review.' >&2; exit 1;
}
if [ -e /var/db/azuracast ] || [ -L /var/db/azuracast ]; then
    echo 'Existing application data root: preserve it and stop for review.' >&2; exit 1
fi
mkdir "$inputs/empty-repositories" "$inputs/cache"
cat > "$inputs/pkg.conf" <<EOF
REPOS_DIR: [ "$inputs/empty-repositories" ]
PKG_CACHEDIR: "$inputs/cache"
ASSUME_ALWAYS_YES: true
EOF
/usr/local/sbin/pkg -C "$inputs/pkg.conf" query '%n|%v' > "$inputs/packages-before.txt"
tab=$(printf '\t')
while IFS="$tab" read -r name version filename expected; do
    case "$filename" in */*|*..*) echo 'Invalid archive basename.' >&2; exit 1;; esac
    [ "$(sha256 -q "$inputs/packages/$filename")" = "$expected" ] || exit 1
    # Name/version is not a build identity (notably PostgreSQL LLVM on/off).
    # Always replace it with these exact SHA-256-reviewed archive bytes.
    /usr/local/sbin/pkg -C "$inputs/pkg.conf" add -f "$inputs/packages/$filename"
done < "$inputs/install-order.tsv"
/usr/local/sbin/pkg -C "$inputs/pkg.conf" query '%n|%v' > "$inputs/packages-after.txt"
set --
while IFS="$tab" read -r name version filename expected; do
    grep -F -x "$name|$version" "$inputs/packages-after.txt" >/dev/null || exit 1
    set -- "$@" "$name"
done < "$inputs/install-order.tsv"
[ "$#" -eq 111 ] || { echo 'Incomplete selected runtime set.' >&2; exit 1; }
# Verify every selected package payload, not just the three application packages.
/usr/local/sbin/pkg -C "$inputs/pkg.conf" check -s "$@"
echo 'PASS: offline candidate installation and installed payload verification.'
