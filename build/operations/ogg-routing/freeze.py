"""Bind the prepared nginx-only operation for one attended administrator run."""
import hashlib
import json
from pathlib import Path

out = Path('/home/anne/ogg-route-reviewed-20261225')
names = ('apply.py', 'plan.json', 'dashboard.conf', 'stations.conf', 'public.conf')
hashes = {name: hashlib.sha256((out/name).read_bytes()).hexdigest() for name in names}
script = '''#!/bin/sh
set -eu
PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin:/usr/local/bin
export PATH
umask 077
[ "$(id -u)" = 0 ]
[ "$(hostname)" = gatekeeper.skydancerfamily.net ]
[ "$(sysctl -n security.jail.jailed)" = 0 ]
source=/home/anne/ogg-route-reviewed-20261225
work=$(mktemp -d /root/radio-ogg-routing.XXXXXXXX)
'''
for name, digest in hashes.items():
    script += f'install -o root -g wheel -m 0400 "$source/{name}" "$work/{name}"\n'
    script += f'[ "$(sha256 -q "$work/{name}")" = {digest} ]\n'
script += '''printf '%s\n' 'Adding exact Ogg routes for both stations; validating and gracefully reloading the two proxies.'
exec /usr/bin/env -i PATH="$PATH" HOME=/root USER=root LOGNAME=root LC_ALL=C /usr/local/bin/python3.12 -I "$work/apply.py" "$work"
'''
(out/'publish-ogg-routes.sh').write_text(script)
hashes['publish-ogg-routes.sh'] = hashlib.sha256(script.encode()).hexdigest()
receipt = {'source_revision': json.loads((out/'plan.json').read_text())['source_revision'],
           'hashes': hashes, 'privileged_execution_performed': False}
(out/'RELEASE-HASHES.json').write_text(json.dumps(receipt, indent=2)+'\n')
print(json.dumps(receipt, indent=2))
