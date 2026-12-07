#!/bin/sh
# Root administrator batch on Gatekeeper; no invocation is requested until the bundle is frozen.
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
LC_ALL=C
export PATH LC_ALL
umask 077
[ "$(id -u)" -eq 0 ] && [ "$(sysctl -n security.jail.jailed)" = 0 ] || exit 77
[ "$(hostname)" = gatekeeper.skydancerfamily.net ] && [ "$#" -eq 2 ] || exit 77
bundle=$1
expected=$2
case "$bundle" in /jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/*/acceptance.tar.gz) ;; *) exit 64;; esac
leaf=${bundle#/jails/build-bsd/home/anne/.cache/azuracast-qualification/application/milestone11/}
leaf=${leaf%/acceptance.tar.gz}
case "$leaf" in ''|.|..|*/*|*[!A-Za-z0-9._-]*) exit 64;; esac
[ "${#expected}" -eq 64 ] || exit 64
case "$expected" in *[!0-9a-f]*) exit 64;; esac
[ "$(jls -j build-bsd -n path)" = path=/jails/build-bsd ] || exit 1
[ "$(jls -j azuracast-test -n path)" = path=/jails/azuracast-test ] || exit 1
work=$(mktemp -d /root/m11-installed-acceptance.XXXXXXXX)
echo "Host evidence: $work"
# Root originals remain private. Export only the fixed curated archive through anne's
# jail-confined identity; root never creates a destination in an anne-writable tree.
handoff()
{
    archive=$1
    M11_HANDOFF_NAME=$2
    writer='set -eu; umask 077; [ "$(/usr/bin/id -u)" -ne 0 ] || exit 77; case "$M11_HANDOFF_NAME" in m11-installed-*.tar.gz) ;; *) exit 64;; esac; case "$M11_HANDOFF_NAME" in */*|*..*) exit 64;; esac; set -C; /bin/cat > "/repos/$M11_HANDOFF_NAME"; /bin/chmod 0400 "/repos/$M11_HANDOFF_NAME"; /sbin/sha256 "/repos/$M11_HANDOFF_NAME"'
    cat "$archive" | jexec build-bsd /usr/bin/env -i PATH="$PATH" M11_HANDOFF_NAME="$M11_HANDOFF_NAME" \
        M11_HANDOFF_SCRIPT="$writer" /usr/bin/su -m anne -c 'exec /bin/sh -c "$M11_HANDOFF_SCRIPT"'
    actual=$(jexec build-bsd /sbin/sha256 -q "/repos/$M11_HANDOFF_NAME")
    [ "$actual" = "$(sha256 -q "$archive")" ] || return 1
}
copy_curated()
{
    source=$1
    destination=$2
    [ -e "$source" ] || return 0
    [ -f "$source" ] && [ ! -L "$source" ] && [ "$(stat -f %u "$source")" = 0 ] || return 1
    [ "$(stat -f %l "$source")" = 1 ] && [ "$(stat -f %z "$source")" -le 67108864 ] || return 1
    install -m 0600 "$source" "$destination"
}
early_failure()
{
    result=$?
    [ "$result" -ne 0 ] || return 0
    trap - EXIT
    printf 'exit_status=%s\n' "$result" > "$work/result.txt"
    mkdir -p "$work/early-curated"
    for name in result.txt construction.log installation.log before-boot.log package-cycle.log after-boot.log jail-before.txt jail-after.txt jail-shutdown.log jail-startup.log host-configuration-before.sha256 host-configuration-after.sha256; do
        copy_curated "$work/$name" "$work/early-curated/$name"
    done
    tar -czf "$work/early-evidence.tar.gz" -C "$work/early-curated" .
    handoff "$work/early-evidence.tar.gz" "m11-installed-$(basename "$work")-early.tar.gz"
    echo "Batch stopped; preserve root originals at $work. No automatic repeat or reset."
    exit "$result"
}
trap early_failure EXIT
install -o root -g wheel -m 0400 "$bundle" "$work/acceptance.tar.gz"
[ "$(sha256 -q "$work/acceptance.tar.gz")" = "$expected" ] || exit 1
# Validate every archive name and type before extraction. No paths supplied by the
# source account are evaluated as shell code or used outside a newly created tree.
member_name()
{
    case "$1" in ''|/*|*[!A-Za-z0-9._,/+-]*) return 1;; esac
    case "$1" in
        artifacts/source.tar.gz|artifacts/vendor.tar.gz|artifacts/frontend.tar.gz|artifacts/frontend_notices.tar.gz|build-package.py|package_archive.py|construct.py|reuse-candidates.py|candidate-reuse.json|license-snapshot.awk|install.sh|host-batch.sh|installed_acceptance.py|installed_slice.php|sftp_slice.php|inputs.json|dependency-manifests.json|install-order.tsv|bundle-files.json|bundle-files.tsv|construction-tools.tsv|bundle-source.json) return 0;;
        packages/*.pkg) tail=${1#packages/}; case "$tail" in */*|.|..|*..*) return 1;; *) return 0;; esac;;
        *) return 1;;
    esac
}
tar -tf "$work/acceptance.tar.gz" > "$work/bundle.members"
tar -tvf "$work/acceptance.tar.gz" > "$work/bundle.headers"
awk 'substr($0,1,1)!="-" {bad=1} END {exit bad}' "$work/bundle.headers"
[ "$(wc -l < "$work/bundle.members")" -eq "$(wc -l < "$work/bundle.headers")" ] || exit 1
while IFS= read -r name; do member_name "$name" || exit 1; done < "$work/bundle.members"
sort "$work/bundle.members" > "$work/bundle.members.sorted"
uniq -d "$work/bundle.members.sorted" > "$work/bundle.duplicates"
[ ! -s "$work/bundle.duplicates" ] || exit 1
jls -j azuracast-test -n jid name path host.hostname > "$work/jail-before.txt"
sha256 /etc/rc.conf /etc/jail.conf.d/azuracast-test.conf > "$work/host-configuration-before.sha256"
build=$(jexec build-bsd mktemp -d /var/tmp/m11-installed-build.XXXXXXXX)
case "$build" in /var/tmp/m11-installed-build.*) ;; *) exit 1;; esac
tar -xf "$work/acceptance.tar.gz" -C "/jails/build-bsd$build" --no-same-owner --no-same-permissions --no-acls --no-xattrs --no-fflags
tab=$(printf '\t')
: > "$work/verified.members"
while IFS="$tab" read -r digest name extra; do
    [ -z "$extra" ] && [ "${#digest}" -eq 64 ] || exit 1
    case "$digest" in *[!0-9a-f]*) exit 1;; esac
    member_name "$name" && [ "$name" != bundle-files.tsv ] || exit 1
    file=/jails/build-bsd$build/$name
    [ -f "$file" ] && [ ! -L "$file" ] && [ "$(sha256 -q "$file")" = "$digest" ] || exit 1
    printf '%s\n' "$name" >> "$work/verified.members"
done < "/jails/build-bsd$build/bundle-files.tsv"
printf '%s\n' bundle-files.tsv >> "$work/verified.members"
sort "$work/verified.members" > "$work/verified.members.sorted"
cmp "$work/bundle.members.sorted" "$work/verified.members.sorted"
tool_count=0
while IFS="$tab" read -r digest tool extra; do
    [ -z "$extra" ] && [ "${#digest}" -eq 64 ] || exit 1
    case "$digest" in *[!0-9a-f]*) exit 1;; esac
    case "$tool" in /usr/local/bin/python3.12|/usr/local/sbin/pkg|/usr/local/bin/zstd|/usr/bin/tar) ;; *) exit 1;; esac
    [ "$(jexec build-bsd /sbin/sha256 -q "$tool")" = "$digest" ] || exit 1
    tool_count=$((tool_count + 1))
done < "/jails/build-bsd$build/construction-tools.tsv"
[ "$tool_count" -eq 4 ] || exit 1
# Only now may any verified contained program run. Nested input archives are
# validated again by the pinned builder before writing the private package stage.
# Read ONLY the two fixed root-private artifacts from the third accepted construction.
# No caller-selected root paths and no rebuild. Old staging stays private and intact.
reuse_root=/jails/build-bsd/var/tmp/m11-installed-build.QrVYxRYC
for directory in "$reuse_root" "$reuse_root/packages"; do
    [ -d "$directory" ] && [ ! -L "$directory" ] && [ "$(stat -f %u "$directory")" = 0 ] || exit 1
    mode=$(stat -f %Lp "$directory")
    [ "$((0$mode & 022))" -eq 0 ] || exit 1
done
[ "$(stat -f %Lp "$reuse_root")" = 700 ] || exit 1
copy_reviewed_candidate()
{
    filename=$1
    digest=$2
    case "$filename:$digest" in
        azuracast-bsd-0.11.0.1796614699.gdae587a367e5.pkg:9e4d371033f2b8c934f9f57b78d9a6d45dbf6a526002eeae1f5c06ec20e30fa9|azuracast-bsd-0.11.0.1796614699.gdae587a367e5_1.pkg:65a18937eaf0a547699ea3ad63db918215d5e2ca7fb259160c83be14ab445b79) ;;
        *) exit 1;;
    esac
    source=$reuse_root/packages/$filename
    [ -f "$source" ] && [ ! -L "$source" ] && [ "$(stat -f %u "$source")" = 0 ] && [ "$(stat -f %l "$source")" = 1 ] || exit 1
    mode=$(stat -f %Lp "$source")
    [ "$((0$mode & 022))" -eq 0 ] && [ "$(stat -f %z "$source")" -le 1073741824 ] || exit 1
    [ "$(sha256 -q "$source")" = "$digest" ] || exit 1
    destination=/jails/build-bsd$build/packages/$filename
    [ ! -e "$destination" ] && [ ! -L "$destination" ] || exit 1
    install -o root -g wheel -m 0400 "$source" "$destination"
    [ "$(sha256 -q "$destination")" = "$digest" ] || exit 1
}
copy_reviewed_candidate azuracast-bsd-0.11.0.1796614699.gdae587a367e5.pkg 9e4d371033f2b8c934f9f57b78d9a6d45dbf6a526002eeae1f5c06ec20e30fa9
copy_reviewed_candidate azuracast-bsd-0.11.0.1796614699.gdae587a367e5_1.pkg 65a18937eaf0a547699ea3ad63db918215d5e2ca7fb259160c83be14ab445b79
jexec build-bsd /usr/bin/env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    /usr/local/bin/python3.12 -I "$build/reuse-candidates.py" "$build" > "$work/construction.log" 2>&1

inputs=$(jexec azuracast-test mktemp -d /var/tmp/m11-installed-inputs.XXXXXXXX)
case "$inputs" in /var/tmp/m11-installed-inputs.*) ;; *) exit 1;; esac
target=/jails/azuracast-test$inputs
chmod 0755 "$target"
mkdir "$target/packages"
for file in install.sh license-snapshot.awk installed_acceptance.py installed_slice.php sftp_slice.php candidate-packages.json package-reuse.json install-order.tsv dependency-manifests.json inputs.json construction-tools.tsv bundle-source.json; do
    install -o root -g wheel -m 0444 "/jails/build-bsd$build/$file" "$target/$file"
done
for file in "/jails/build-bsd$build"/packages/*.pkg; do
    install -o root -g wheel -m 0444 "$file" "$target/packages/$(basename "$file")"
done
evidence=$(jexec azuracast-test mktemp -d /var/tmp/m11-installed-evidence.XXXXXXXX)
case "$evidence" in /var/tmp/m11-installed-evidence.*) ;; *) exit 1;; esac
chmod 0711 "/jails/azuracast-test$evidence"
printf '%s\n' "$inputs" "$evidence" > "$work/jail-paths.txt"
status=0
jexec azuracast-test /bin/sh "$inputs/install.sh" "$inputs" > "$work/installation.log" 2>&1 || status=$?
if [ "$status" -eq 0 ]; then
    jexec azuracast-test /usr/local/bin/python3.12 -I "$inputs/installed_acceptance.py" before-boot \
        --inputs "$inputs" --evidence "$evidence" > "$work/before-boot.log" 2>&1 || status=$?
fi
if [ "$status" -eq 0 ]; then
    jexec azuracast-test /usr/local/bin/python3.12 -I "$inputs/installed_acceptance.py" package-cycle \
        --inputs "$inputs" --evidence "$evidence" > "$work/package-cycle.log" 2>&1 || status=$?
fi
if [ "$status" -eq 0 ]; then
    /usr/bin/time -p /usr/sbin/service jail stop azuracast-test > "$work/jail-shutdown.log" 2>&1 || status=$?
    if [ "$status" -eq 0 ] && jls -j azuracast-test jid >/dev/null 2>&1; then status=1; fi
    if [ "$status" -eq 0 ]; then
        /usr/bin/time -p /usr/sbin/service jail start azuracast-test > "$work/jail-startup.log" 2>&1 || status=$?
    fi
    if [ "$status" -eq 0 ]; then
        jls -j azuracast-test -n jid name path host.hostname > "$work/jail-after.txt"
        # jexec by name resolves the new jail; no stale JID is reused.
        jexec azuracast-test /usr/local/bin/python3.12 -I "$inputs/installed_acceptance.py" after-boot \
            --inputs "$inputs" --evidence "$evidence" > "$work/after-boot.log" 2>&1 || status=$?
    fi
fi
sha256 /etc/rc.conf /etc/jail.conf.d/azuracast-test.conf > "$work/host-configuration-after.sha256"
cmp "$work/host-configuration-before.sha256" "$work/host-configuration-after.sha256" || status=1
printf 'exit_status=%s\nbundle_sha256=%s\n' "$status" "$expected" > "$work/result.txt"
# Root originals and installed state remain in place on either outcome. No automatic repeat/reset.
curated="$work/curated"
mkdir "$curated"
for file in construction.log installation.log result.txt jail-before.txt jail-after.txt host-configuration-before.sha256 host-configuration-after.sha256 before-boot.log package-cycle.log after-boot.log jail-shutdown.log jail-startup.log; do
    copy_curated "$work/$file" "$curated/$file"
done
for file in /jails/azuracast-test"$evidence"/first-run-handoff.json /jails/azuracast-test"$evidence"/commands.jsonl /jails/azuracast-test"$evidence"/runtime-profile.json /jails/azuracast-test"$evidence"/userland-version.log /jails/azuracast-test"$evidence"/installed-identities.json /jails/azuracast-test"$evidence"/installed-binary-sha256.json /jails/azuracast-test"$evidence"/installed-library-layout.log /jails/azuracast-test"$evidence"/*-result.json /jails/azuracast-test"$evidence"/*-decoded.json \
    /jails/azuracast-test"$evidence"/*-database.json /jails/azuracast-test"$evidence"/*-nowplaying-*.json \
    /jails/azuracast-test"$evidence"/*.pcm; do
    copy_curated "$file" "$curated/$(basename "$file")"
done
for file in candidate-packages.json package-reuse.json install-order.tsv packages-before.txt packages-after.txt package-verification.tsv dependency-manifests.json inputs.json construction-tools.tsv bundle-source.json; do
    copy_curated "$target/$file" "$curated/$file"
done
trap - EXIT
tar -czf "$work/curated-evidence.tar.gz" -C "$curated" .
handoff "$work/curated-evidence.tar.gz" "m11-installed-$(basename "$work").tar.gz"
echo "Qualification exit: $status; root originals: $work; no repeat or cleanup requested."
exit "$status"
