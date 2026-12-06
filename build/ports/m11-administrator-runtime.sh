#!/bin/sh
# Candidate package construction only, by the administrator inside build-bsd.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
case "${1:-}" in --help|-h) echo 'Administrator-only M11 runtime candidate build; no installation or activation.'; exit 0;; '') ;; *) exit 64;; esac
[ "$(/bin/hostname)" = bsdbuild.skydancerfamily.net ] || { echo 'Wrong jail: run only inside build-bsd.' >&2; exit 1; }
[ "$(/sbin/sysctl -n security.jail.jailed)" = 1 ] || exit 1
[ "$(/usr/bin/id -u)" = 0 ] || { echo 'Administrator execution is required.' >&2; exit 1; }
base=/usr/local/poudriere/ports/default
snapshot=a30068d7f5bed23d68a3fdf398fa4cae82498cdc
archive=/home/anne/.cache/azuracast-qualification/application/milestone11/m11-runtime-overlay-v1.tar.gz
expected=68acfb13750df0dc88f4c5ad9f447ec0c50041e86e80e0254fb70ac027cfbd93
inputs=/usr/local/poudriere/m11-inputs
overlay=/usr/local/poudriere/ports/azuracastm11runtime
configuration=/usr/local/etc/poudriere.d/freebsd151-amd64-default-m11runtime-make.conf
configuration_sha=d3dadf1a9cfa236b200e946e17e49f768cc34ca6b507e737449908885a51d3c2
[ "$(/usr/local/bin/poudriere version)" = poudriere-git-3.4.8 ] || { echo 'Review changed Poudriere version.' >&2; exit 1; }
[ "$(/usr/local/bin/git -C "$base" rev-parse HEAD)" = "$snapshot" ] || exit 1
/usr/local/bin/git -C "$base" diff --quiet HEAD --
[ ! -e "$overlay" ] && [ ! -L "$overlay" ] || { echo 'Candidate overlay already exists; preserve and inspect it.' >&2; exit 1; }
[ ! -e "$configuration" ] && [ ! -L "$configuration" ] || { echo 'Set configuration already exists; preserve and inspect it.' >&2; exit 1; }
repository=/usr/local/poudriere/data/packages/freebsd151-amd64-default-m11runtime
[ ! -e "$repository" ] && [ ! -L "$repository" ] || { echo 'Candidate package set already exists; explicit resume review required.' >&2; exit 1; }
[ -d "$inputs" ] && [ ! -L "$inputs" ] && [ "$(/usr/bin/stat -f %u "$inputs")" = 0 ] || exit 1
frozen=$inputs/runtime-overlay-$expected.tar.gz
[ ! -e "$frozen" ] && [ ! -L "$frozen" ] || { echo 'Frozen input exists; inspect it before an explicit resume.' >&2; exit 1; }
/usr/bin/install -o root -g wheel -m 0444 "$archive" "$frozen"
[ "$(/sbin/sha256 -q "$frozen")" = "$expected" ] || { echo 'Runtime input checksum mismatch.' >&2; exit 1; }
/usr/bin/install -d -o root -g wheel -m 0755 "$overlay"
/usr/bin/tar -xpf "$frozen" -C "$overlay"
[ "$(/sbin/sha256 -q "$overlay/m11runtime-make.conf")" = "$configuration_sha" ] || exit 1
/usr/bin/install -o root -g wheel -m 0444 "$overlay/m11runtime-make.conf" "$configuration"
/usr/local/bin/poudriere jail -l
/usr/local/bin/poudriere ports -c -m null -p azuracastm11runtime -M "$overlay"
/usr/local/bin/poudriere bulk -j freebsd151-amd64 -p default -O azuracastm11runtime \
    -z m11runtime -J 2:1 -t -f "$overlay/runtime-origins"
echo 'Candidate build finished. Preserve logs, actual options, vulnerability outcomes and package manifests/hashes.'
echo 'Do not install these packages into build-bsd or azuracast-test yet. This is not a complete application distribution.'
