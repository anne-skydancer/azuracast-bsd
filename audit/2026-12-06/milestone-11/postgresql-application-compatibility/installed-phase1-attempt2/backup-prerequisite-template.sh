# The existing migration command writes its recovery dump to this standard path.
# Prepare only this disposable fixture directory; never chown existing data.
if [ -e /var/azuracast ] || [ -L /var/azuracast ]; then
 [ -d /var/azuracast ] && [ ! -L /var/azuracast ] && [ "$(stat -f %u /var/azuracast)" = 0 ] && [ "$(stat -f %Lp /var/azuracast)" = 755 ] || die 'Unexpected application parent; preserve and review it.'
else
 install -d -o root -g wheel -m 0755 /var/azuracast
fi
if [ -e /var/azuracast/backups ] || [ -L /var/azuracast/backups ]; then
 [ -d /var/azuracast/backups ] && [ ! -L /var/azuracast/backups ] && [ "$(stat -f %u /var/azuracast/backups)" = "$uid" ] && [ "$(stat -f %Lp /var/azuracast/backups)" = 700 ] || die 'Unexpected backup directory; preserve and review it.'
 [ -z "$(find /var/azuracast/backups -mindepth 1 -print)" ] || die 'Existing backup data must be reviewed, never overwritten or restored blindly.'
else
 install -d -o m11pgqual -g m11pgqual -m 0700 /var/azuracast/backups
fi
backup_owned=yes
stat -f '%N|%u|%g|%Lp' /var/azuracast /var/azuracast/backups >"$work/backup-prerequisite.txt"
