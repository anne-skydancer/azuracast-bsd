#!/bin/sh
# Package transaction hook: identities/directories only. No bootstrap, listener, database or service activation.
set -eu
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
[ "$(id -u)" -eq 0 ] || exit 77
if ! pw groupshow azuracast >/dev/null 2>&1; then pw groupadd azuracast; fi
if ! pw usershow azuracast >/dev/null 2>&1; then
    pw useradd azuracast -g azuracast -d /var/db/azuracast -s /usr/sbin/nologin -w no \
        -c 'AzuraCast application services'
fi
[ "$(id -u azuracast)" -ne 0 ] || exit 77
record=$(pw usershow azuracast -7)
home=$(printf '%s\n' "$record" | cut -d : -f 6)
shell=$(printf '%s\n' "$record" | cut -d : -f 7)
[ "$home" = /var/db/azuracast ] && [ "$shell" = /usr/sbin/nologin ] || {
    echo 'Existing service identity needs administrator review; it was not modified.' >&2; exit 1;
}
if [ ! -e /var/db/azuracast ]; then
    install -d -o azuracast -g azuracast -m 0700 /var/db/azuracast
fi
[ ! -L /var/db/azuracast ] && [ -d /var/db/azuracast ] \
    && [ "$(stat -f %u /var/db/azuracast)" -eq "$(id -u azuracast)" ] || exit 77
install -d -o root -g wheel -m 0755 /usr/local/etc/azuracast
if [ ! -e /usr/local/etc/azuracast/newsyslog.conf ] && [ ! -L /usr/local/etc/azuracast/newsyslog.conf ]; then
    install -o root -g wheel -m 0644 /usr/local/etc/azuracast/newsyslog.conf.sample \
        /usr/local/etc/azuracast/newsyslog.conf
fi
echo 'AzuraCast installed. Run azuracast-bootstrap explicitly to initialize or recover the application.'
echo 'Default ports 80/443 require an administrator-approved native binding policy; custom ports are supported.'
