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
# Compare stable build metadata rather than installation-local state such as
# install time, automatic/locked status, reverse dependencies or repository name.
# File-manifest checksums are included, then check -s reads the actual payload.
package_snapshot()
{
    kind=$1
    selector=$2
    output=$3
    : > "$output.unsorted"
    for format in 'identity|%n|%v|%o|%q|%Q|%p|%sb|%l' \
        'option|%Ok|%Ov' 'dependency|%dn|%do|%dv' 'file|%Fp|%Fs' \
        'directory|%D' 'annotation|%At|%Av' 'required-library|%B' \
        'provided-library|%b' 'license|%L' 'category|%C' 'user|%U' \
        'group|%G' 'provides|%y' 'requires|%Y'; do
        if [ "$kind" = archive ]; then
            /usr/local/sbin/pkg -C "$inputs/pkg.conf" query -F "$selector" "$format" >> "$output.unsorted" || return 1
        else
            /usr/local/sbin/pkg -C "$inputs/pkg.conf" query "$format" "$selector" >> "$output.unsorted" || return 1
        fi
    done
    if [ "$kind" = archive ]; then reference=$output.unsorted
    else reference=$inputs/archive-$selector.metadata; fi
    # Native installed licenses are one group_concat row. Bind every identifier
    # to the frozen archive without changing logic or any other metadata/payload check.
    LC_ALL=C awk -f "$inputs/license-snapshot.awk" "$reference" "$output.unsorted" > "$output.canonical" || return 1
    LC_ALL=C sort "$output.canonical" > "$output" || return 1
}
: > "$inputs/package-verification.tsv"
tab=$(printf '\t')
while IFS="$tab" read -r name version filename expected; do
    case "$name" in ''|-*|*[!A-Za-z0-9_.+-]*) exit 1;; esac
    case "$filename" in */*|*..*) echo 'Invalid archive basename.' >&2; exit 1;; esac
    [ "$(sha256 -q "$inputs/packages/$filename")" = "$expected" ] || exit 1
    package_snapshot archive "$inputs/packages/$filename" "$inputs/archive-$name.metadata"
    reason=metadata_unavailable
    if package_snapshot installed "$name" "$inputs/before-$name.metadata"; then
        reason=metadata_differs
        if cmp -s "$inputs/archive-$name.metadata" "$inputs/before-$name.metadata"; then
            reason=payload_differs
            if /usr/local/sbin/pkg -C "$inputs/pkg.conf" check -s "$name" > "$inputs/before-$name.payload.log" 2>&1; then
                reason=verified_exact
            fi
        fi
    fi
    if [ "$reason" = verified_exact ]; then
        action=retained
    else
        action=installed
        /usr/local/sbin/pkg -C "$inputs/pkg.conf" add -f "$inputs/packages/$filename"
        package_snapshot installed "$name" "$inputs/after-$name.metadata"
        cmp "$inputs/archive-$name.metadata" "$inputs/after-$name.metadata"
        /usr/local/sbin/pkg -C "$inputs/pkg.conf" check -s "$name" > "$inputs/after-$name.payload.log" 2>&1
    fi
    printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$version" "$action" "$reason" \
        "$(sha256 -q "$inputs/archive-$name.metadata")" >> "$inputs/package-verification.tsv"
done < "$inputs/install-order.tsv"
/usr/local/sbin/pkg -C "$inputs/pkg.conf" query '%n|%v' > "$inputs/packages-after.txt"
set --
while IFS="$tab" read -r name version filename expected; do
    grep -F -x "$name|$version" "$inputs/packages-after.txt" >/dev/null || exit 1
    package_snapshot installed "$name" "$inputs/final-$name.metadata"
    cmp "$inputs/archive-$name.metadata" "$inputs/final-$name.metadata"
    set -- "$@" "$name"
done < "$inputs/install-order.tsv"
[ "$#" -eq 111 ] || { echo 'Incomplete selected runtime set.' >&2; exit 1; }
# Verify every selected package payload, not just the three application packages.
/usr/local/sbin/pkg -C "$inputs/pkg.conf" check -s "$@"
echo 'PASS: offline candidate installation and installed payload verification.'
