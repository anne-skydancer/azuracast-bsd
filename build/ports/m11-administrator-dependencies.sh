#!/bin/sh
# Administrator-only, reviewed dependency construction. Never install packages in build-bsd.
set -eu
[ "$(/usr/bin/id -u)" -eq 0 ] || { echo 'Run only as the administrator inside build-bsd.' >&2; exit 1; }
base=/usr/local/poudriere/ports/default
snapshot=a30068d7f5bed23d68a3fdf398fa4cae82498cdc
archive=/home/anne/.cache/azuracast-qualification/application/milestone11/m11-dependency-overlay.tar.gz
expected=a2ee41842445cd84cd555a7c7332095b6bcf769c153767e8938fede2c00f209f
inputs=/usr/local/poudriere/m11-inputs
overlay=/usr/local/poudriere/ports/azuracastm11
[ "$(/usr/local/bin/poudriere version)" = 'poudriere-git-3.4.8' ] || { echo 'Review changed Poudriere version.' >&2; exit 1; }
[ "$(/usr/local/bin/git -C "$base" rev-parse HEAD)" = "$snapshot" ] || { echo 'Review changed base ports snapshot.' >&2; exit 1; }
/usr/local/bin/git -C "$base" diff --quiet HEAD --
[ ! -e "$overlay" ] && [ ! -L "$overlay" ] || { echo 'Overlay target already exists; inspect it rather than overwriting.' >&2; exit 1; }
[ ! -L "$inputs" ] || { echo 'Input directory must not be a symlink.' >&2; exit 1; }
if [ -e "$inputs" ]; then
    [ -d "$inputs" ] && [ "$(/usr/bin/stat -f %u "$inputs")" -eq 0 ] || { echo 'Input directory must be administrator-owned.' >&2; exit 1; }
fi
/usr/bin/install -d -o root -g wheel -m 0755 "$inputs"
frozen="$inputs/dependency-overlay-$expected.tar.gz"
[ ! -e "$frozen" ] && [ ! -L "$frozen" ] || { echo 'Frozen input already exists; inspect its checksum and resume explicitly.' >&2; exit 1; }
/usr/bin/install -o root -g wheel -m 0444 "$archive" "$frozen"
[ "$(/sbin/sha256 -q "$frozen")" = "$expected" ] || { echo 'Frozen input checksum mismatch; do not extract.' >&2; exit 1; }
/usr/bin/install -d -o root -g wheel -m 0755 "$overlay"
/usr/bin/tar -xzf "$frozen" -C "$overlay" --strip-components 3 --no-same-owner
/usr/sbin/chown -R root:wheel "$overlay"
/bin/chmod -R u=rwX,go=rX "$overlay"
/usr/local/bin/poudriere ports -c -m null -p azuracastm11 -M "$overlay"
/usr/local/bin/poudriere bulk -j freebsd151-amd64 -p default -O azuracastm11 \
    -z m11deps -J 2:1 -t -f "$overlay/dependency-origins"
echo 'Dependency build finished. Preserve the Poudriere logs, repository metadata and package hashes. No application was installed or activated.'
