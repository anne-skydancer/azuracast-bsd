"""Generate review artifacts ONLY. Never installs files or enables doas."""
import argparse, hashlib, pathlib, re, shutil
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--host-batch',type=pathlib.Path,required=True)
p.add_argument('--bundle',type=pathlib.Path,required=True)
p.add_argument('--gatekeeper-bundle-path',required=True)
p.add_argument('--output',type=pathlib.Path,required=True)
a=p.parse_args()
pattern=r'/jails/build-bsd/home/anne/\.cache/azuracast-qualification/application/milestone11/([A-Za-z0-9._-]+)/acceptance\.tar\.gz'
m=re.fullmatch(pattern,a.gatekeeper_bundle_path)
if not m or m.group(1) in ('.','..'):p.error('Expected one frozen handoff directory under milestone11')
if a.host_batch.is_symlink() or a.bundle.is_symlink():p.error('Provide ordinary source files, not symlinks')
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
    return h.hexdigest()
bundle_sha=sha(a.bundle);batch_sha=sha(a.host_batch)
a.output.mkdir(mode=0o700) # Refuse to overwrite any existing release.
shutil.copyfile(a.host_batch,a.output/'host-batch.sh')
if sha(a.output/'host-batch.sh')!=batch_sha:raise RuntimeError('Host-batch copy changed')
manifest=a.gatekeeper_bundle_path+'\n'+bundle_sha+'\n'+batch_sha+'\n'
(a.output/'release.manifest').write_bytes(manifest.encode('ascii'))
review_sha=hashlib.sha256(manifest.encode('ascii')).hexdigest()
(a.output/'approval.NOT_ENABLED').write_text(review_sha+'\n')
(a.output/'REVIEW-ONLY.txt').write_text('Not an approval or activation. No live permissions changed.\nReview release.manifest, host-batch.sh, the bundle and the private runner together.\nOnly an authenticated administrator, after the batch is reviewed, may stage the root-owned files and create approved.sha256.\n')
print('Review artifacts prepared. No doas policy or root-owned files were changed.')
print('Release manifest SHA256: '+review_sha)
