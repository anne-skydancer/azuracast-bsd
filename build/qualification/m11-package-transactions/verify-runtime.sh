#!/bin/sh
# READ-ONLY verification. Never install, fetch or repair runtime packages.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(id -u)" -eq 0 ] && [ "$(hostname)" = azuracast-test.skydancerfamily.net ] || exit 77
[ "$(sysctl -n security.jail.jailed)" = 1 ] || exit 77
inputs=$1
case "$inputs" in /var/tmp/m11-transactions-inputs.*) ;; *) exit 64;; esac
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

scope=${2:-all}
case "$scope" in all|application) ;; *) exit 64;; esac
tab=$(printf '\t')
count=0
if [ "$scope" = all ]; then
while IFS="$tab" read -r name version filename expected; do
    case "$name" in ''|-*|*[!A-Za-z0-9_.+-]*) exit 1;; esac
    case "$filename" in */*|*..*) exit 1;; esac
    [ "$name" != azuracast-bsd ] || exit 1
    [ "$(sha256 -q "$inputs/packages/$filename")" = "$expected" ] || exit 1
    package_snapshot archive "$inputs/packages/$filename" "$inputs/archive-$name.metadata"
    package_snapshot installed "$name" "$inputs/installed-$name.metadata"
    cmp "$inputs/archive-$name.metadata" "$inputs/installed-$name.metadata"
    /usr/local/sbin/pkg -C "$inputs/pkg.conf" check -s "$name"
    count=$((count+1))
done < "$inputs/runtime-order.tsv"
[ "$count" -eq 110 ] || exit 1
fi
# The app reference is either the old registered archive (preflight only) or a
# newly built variant; metadata must match completely, including native license IDs.
package_snapshot archive "$inputs/app-reference.pkg" "$inputs/archive-azuracast-bsd.metadata"
package_snapshot installed azuracast-bsd "$inputs/installed-azuracast-bsd.metadata"
cmp "$inputs/archive-azuracast-bsd.metadata" "$inputs/installed-azuracast-bsd.metadata"
printf 'PASS: selected runtime scope=%s; application metadata exact\n' "$scope"
