"""Add exact Ogg counterparts to the existing MP3 publication locations."""
import hashlib
import json
from pathlib import Path
import re
import sys

TARGETS = {
    'dashboard.conf': '/jails/proxy-in/usr/local/etc/nginx/conf.d/radioskydancer.conf',
    'stations.conf': '/jails/proxy-in/usr/local/etc/nginx/conf.d/zz-radio-stations.conf',
    'public.conf': '/jails/proxy-out/usr/local/etc/nginx/radio-public.conf',
}


def ogg_locations(text):
    pattern = re.compile(r'(?m)^[ \t]*location\s*=\s*(/[^\s{}]*radio\.mp3)\s*\{')
    additions = []
    for match in pattern.finditer(text):
        depth, quote, escape, comment = 0, None, False, False
        for end in range(match.end()-1, len(text)):
            char = text[end]
            if comment:
                comment = char != '\n'
                continue
            if escape:
                escape = False
                continue
            if char == '\\':
                escape = True
                continue
            if quote:
                if char == quote:
                    quote = None
                continue
            if char in ('"', "'"):
                quote = char
            elif char == '#':
                comment = True
            elif char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    break
        else:
            raise RuntimeError('Unclosed existing MP3 location')
        new_path = match[1].replace('radio.mp3', 'radio.ogg')
        if re.search(r'location\s*=\s*'+re.escape(new_path)+r'\s*\{', text):
            raise RuntimeError('Ogg location already exists; preserve live edits')
        block = text[match.start():end+1].replace('radio.mp3', 'radio.ogg')
        additions.append((end+1, '\n\n'+block, new_path))
    if not additions:
        raise RuntimeError('No existing MP3 publication locations found')
    after = text
    for index, block, _ in reversed(additions):
        after = after[:index]+block+after[index:]
    # Prove the existing config is byte-for-byte unchanged outside additions.
    recovered = after
    offset = 0
    for index, block, _ in additions:
        at = index+offset
        assert after[at:at+len(block)] == block
        offset += len(block)
    for index, block, _ in reversed(additions):
        before_offset = sum(len(item[1]) for item in additions if item[0] < index)
        at = index+before_offset
        recovered = recovered[:at]+recovered[at+len(block):]
    assert recovered == text
    return after, [path for _, _, path in additions]


def main():
    before, out, revision, peer = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    out.mkdir()
    plan = {'source_revision': revision, 'public_peer': peer, 'files': {}}
    for name, target in TARGETS.items():
        original = (before/name).read_bytes()
        updated, paths = ogg_locations(original.decode())
        (out/name).write_bytes(updated.encode())
        plan['files'][name] = {'target': target, 'before_sha256': hashlib.sha256(original).hexdigest(),
                              'after_sha256': hashlib.sha256(updated.encode()).hexdigest(), 'added_paths': paths,
                              'outside_additions_unchanged': True}
    (out/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    print(json.dumps(plan, indent=2))


if __name__ == '__main__':
    main()
