#!/bin/sh
# Prepare self-contained storage inside the integrated jail. No mounts, ZFS,
# remote adapters, data migration or recursive ownership changes are performed.
# DESTDIR supports staging a new jail filesystem for qualification/packaging.
set -eu

dest="${DESTDIR:-}"
if [ -n "$dest" ]; then
    case "$dest" in /*) : ;; *) echo "DESTDIR must be absolute" >&2; exit 1 ;; esac
    [ -d "$dest" ] || { echo "DESTDIR must already exist" >&2; exit 1; }
    dest=$(realpath "$dest")
    [ "$dest" != / ] || dest=""
fi
app_owner="${APP_OWNER:-azuracast}"
app_group="${APP_GROUP:-azuracast}"
pg_owner="${PG_OWNER:-postgres}"
pg_group="${PG_GROUP:-postgres}"

for path in www stations backups docs storage storage/uploads storage/stereo_tool \
    storage/geoip storage/sftpgo storage/acme dbip centrifugo sftpgo/persist \
    sftpgo/backups sftpgo/env.d; do
    install -d -m 0750 -o "$app_owner" -g "$app_group" "$dest/var/azuracast/$path"
done
for path in www_tmp www_tmp/nginx_client www_tmp/nginx_fastcgi www_tmp/nginx_cache \
    www_tmp/nginx_proxy www_tmp/nginx_uwsgi www_tmp/nginx_scgi www_tmp/sftpgo_temp; do
    install -d -m 0770 -o "$app_owner" -g "$app_group" "$dest/var/azuracast/$path"
done
if [ ! -e "$dest/var/db/postgres" ]; then
    install -d -m 0700 -o "$pg_owner" -g "$pg_group" "$dest/var/db/postgres"
fi
# Station::ensureDirectoriesExist creates each station's media, recordings,
# podcasts and temporary paths when it is created, preserving explicit sharing.
printf '%s\n' 'Prepared jail-local state, station and temporary roots; remote storage remains optional.'
