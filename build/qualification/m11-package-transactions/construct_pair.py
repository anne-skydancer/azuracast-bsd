"""Future administrator construction + ACTUAL corrected-pair equality gate. Never run in preparation."""
import copy,hashlib,json,os,subprocess,sys,tarfile
from pathlib import Path

def compare_records(base, upgrade):
    if base['payload'] != upgrade['payload']:
        raise RuntimeError('Corrected package pair payload/header/mode inventory differs')
    left = copy.deepcopy(base['manifest']); right = copy.deepcopy(upgrade['manifest'])
    version = left.pop('version'); newer = right.pop('version')
    if newer != version + '_1' or left != right:
        raise RuntimeError('Corrected package pair manifest differs beyond revision')
    if set(left.get('scripts', {})) != {'pre-install','pre-deinstall','post-install'}:
        raise RuntimeError('Corrected pair lifecycle hook contract is incomplete')
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',',':')).encode()
    return {'status':'passed','payload_and_headers_sha256':hashlib.sha256(canonical(base['payload'])).hexdigest(),
        'files':len(base['payload']),'wire_hooks_sha256':hashlib.sha256(canonical(left['scripts'])).hexdigest(),
        'manifest_difference':['version'],'base_version':version,'upgrade_version':newer}

def actual_archive(path):
    proc = subprocess.Popen(['/usr/local/bin/zstd','-q','-d','-c',str(path)],stdout=subprocess.PIPE)
    payload = {}; manifest = None; seen = set()
    try:
        with tarfile.open(fileobj=proc.stdout,mode='r|') as t:
            for m in t:
                if not m.isfile() or m.name in seen: raise RuntimeError('Invalid actual pair archive inventory')
                seen.add(m.name)
                with t.extractfile(m) as f:
                    if m.name == '+MANIFEST': manifest = json.load(f)
                    elif m.name == '+COMPACT_MANIFEST': f.read()
                    else:
                        digest = hashlib.sha256()
                        for chunk in iter(lambda:f.read(1048576),b''):digest.update(chunk)
                        payload[m.name] = [digest.hexdigest(),m.size,m.mode,m.uid,m.gid,m.uname,m.gname,m.mtime]
        if proc.wait(timeout=30) != 0 or manifest is None: raise RuntimeError('Actual pair archive read failed')
        return {'payload':payload,'manifest':manifest}
    finally:
        if proc.poll() is None:proc.kill();proc.wait()

def main():
    if os.getuid()!=0 or os.uname().nodename!='bsdbuild.skydancerfamily.net':raise SystemExit('Reviewed administrator package construction in build-bsd only')
    root = Path(sys.argv[1]).resolve()
    if root.parent != Path('/root') or not root.name.startswith('m11-transactions-build.'): raise RuntimeError('Protected fixed construction path required')
    subprocess.run(['/usr/local/bin/python3.12','-I',str(root/'construct.py'),str(root)],check=True)
    records = json.loads((root/'candidate-packages.json').read_text()); actual = {}
    for variant in ['base','upgrade']:
        item = records[variant]; path = root/'packages'/item['filename']
        if path.parent != root/'packages' or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:raise RuntimeError('Pair candidate binding differs')
        actual[variant] = actual_archive(path)
    proof = compare_records(actual['base'], actual['upgrade'])
    if proof['files'] != 14460:raise RuntimeError('Corrected pair file inventory differs')
    proof['packages'] = {name:{'filename':v['filename'],'sha256':v['sha256']} for name,v in records.items()}
    (root/'corrected-pair-comparison.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('PASS: actual corrected archives have identical payload/header/hook contracts; version revision only')
if __name__=='__main__':main()
