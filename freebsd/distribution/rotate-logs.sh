#!/bin/sh
# Rotate only application logs, under the application identity and the native lifetime owner.
set -eu
[ "$(/usr/bin/id -u)" -ne 0 ] || { echo 'Run log rotation as the application service identity.' >&2; exit 77; }
[ -d /var/db/azuracast/service-state ] && [ -f /var/db/azuracast/bootstrap/state.json ] || exit 0
exec /usr/bin/lockf -k -t 0 /var/db/azuracast/bootstrap/log-rotation.lock \
    /usr/sbin/newsyslog -r -f /usr/local/etc/azuracast/newsyslog.conf
