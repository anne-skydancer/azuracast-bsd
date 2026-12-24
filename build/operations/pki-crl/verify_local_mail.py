"""Read only the exact requested CRL test message; never modify mailbox state."""
from email import policy
from email.parser import BytesParser
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import sys

receipt = json.loads(Path(sys.argv[1]).read_text())
assert receipt['status'] == 'passed' and receipt['notification_only']
test = receipt['test_warning']
assert test['recipient'] == 'anne' and test['delivery'] == 'delivered to local mailbox'
assert receipt['storage_before'] == receipt['storage_after'] == {'mounted': 'no', 'keystatus': 'unavailable'}
path = Path('/var/mail/anne')
metadata = path.lstat()
assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.geteuid() == pwd.getpwnam('anne').pw_uid
assert metadata.st_size <= 16*1024*1024, 'Mailbox exceeds this focused test-message inspection bound'
with path.open('rb') as handle:
    raw = handle.read()
matches = []
for part in re.split(br'(?m)(?=^From )', raw):
    if not part:
        continue
    header = part.split(b'\n\n', 1)[0]
    if test['message_id'].encode() not in header:
        continue
    message = BytesParser(policy=policy.default).parsebytes(part)
    if str(message['Message-ID']) == test['message_id']:
        matches.append((message, part))
assert len(matches) == 1, 'Expected exactly one copy of the requested test message'
message, encoded = matches[0]
assert str(message['To']) == 'anne' and str(message['Subject']) == 'TEST: Gatekeeper CRL expiry'
body = message.get_body(preferencelist=('plain',)).get_content()
assert 'SAME daily warning delivery path' in body
assert '2027-06-22T06:13:05+00:00' in body
assert 'http://pki.skydancerfamily.net/root.crl' in body
print(json.dumps({'mailbox_receipt_verified': True, 'mailbox': str(path),
    'message_id': test['message_id'], 'subject': str(message['Subject']), 'to': str(message['To']),
    'date': str(message['Date']), 'message_sha256': hashlib.sha256(encoded).hexdigest(),
    'contains_current_CRL_dates': True, 'mailbox_modified': False, 'CA_storage_unchanged': True}, indent=2))
