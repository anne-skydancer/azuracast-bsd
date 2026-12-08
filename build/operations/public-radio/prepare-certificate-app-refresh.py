"""Freeze only the necessary repaired application inputs; no package construction."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

R=Path('/repos/azuracast-bsd')
B=Path('/home/anne/.cache/azuracast-qualification/application/milestone11')
old=B/'stereo-package-upgrade-20261208'
revision='a9d4ebd946eb41c6ea5dbb6f045ada8b1502be70'
engine_revision='4cd2747ed2b002a29a17d2b6f25d31023a134a7d'
cli_sha='de361d27af8e0e323b5fb8b774f60c5cef80f5b09ae74d76692dd2e7940fea43'
root=B/'certificate-cli-app-refresh-a9d4'
root.mkdir(mode=0o700,exist_ok=False)
def git(*args):return subprocess.check_output(['git','-C',str(R),*args],text=True).strip()
assert git('diff','--name-only',engine_revision,revision,'--','backend')=='backend/bin/azuractl'
assert not git('diff','--name-only',engine_revision,revision,'--','frontend','translations','engine','composer.lock','package-lock.json','package.json','.node-version','vite.config.js','biome.json','util/biome-lint.mjs')
assert hashlib.sha256(subprocess.check_output(['git','-C',str(R),'show',revision+':backend/bin/azuractl'])).hexdigest()==cli_sha
fixture=json.loads(Path('/home/anne/certificate-cli-full-result.json').read_text())
assert fixture['passed'] and fixture['fixed_cli_sha256']==cli_sha and fixture['fixture_credentials_and_pem_absent_from_cli_output']
prior=json.loads((old/'application-inputs/inputs.json').read_text())
manifest=prior['manifest']
manifest['version']='pending'
manifest['comment']='Native AzuraCast-BSD; repaired certificate CLI initialization and Stereo Tool removal'
manifest['annotations']['certificate_cli_sha256']=cli_sha
manifest['annotations']['engine_source_commit']=engine_revision
manifest['annotations']['reused_engine_package_sha256']='4c9cf63db8164b5336d9b779648e75f6bf7dfe61172f8c064dea6275ab66541e'
(root/'manifest-template.json').write_text(json.dumps(manifest,indent=2)+'\n')
vendor=prior['artifacts']['vendor']
subprocess.run(['/usr/local/bin/python3.12',str(R/'freebsd/distribution/prepare-inputs.py'),'--revision',revision,
 '--output',str(root/'application-inputs'),'--manifest-template',str(root/'manifest-template.json'),
 '--vendor',vendor['path'],'--vendor-sha256',vendor['sha256'],'--frontend-record',str(old/'frontend.json'),
 '--frontend-notices-record',str(B/'frontend-remediation.3EZG8diq/frontend-license-artifact.json')],check=True)
frozen=root/'frozen';frozen.mkdir();(frozen/'artifacts').mkdir()
inputs=json.loads((root/'application-inputs/inputs.json').read_text())
for name,entry in inputs['artifacts'].items():
    original=Path(entry['path'])
    assert hashlib.sha256(original.read_bytes()).hexdigest()==entry['sha256']
    shutil.copyfile(original,frozen/'artifacts'/original.name)
    entry['path']='artifacts/'+original.name
(frozen/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
(frozen/'candidate.json').write_text(json.dumps({'source_commit':revision,'engine_source_commit':engine_revision,
 'certificate_cli_sha256':cli_sha,'engine_reused':True,'engine_payload_rebuilt':False},indent=2)+'\n')
shutil.copyfile('/home/anne/stereo-upgrade-installed-baseline.json',frozen/'baseline.json')
engine=json.loads((old/'engine-manifest.json').read_text())
engine['shlibs_required']=['libc.so.7','libgcc_s.so.1','libm.so.5','libthr.so.3']
(frozen/'engine-manifest.json').write_text(json.dumps(engine,indent=2)+'\n')
for name in ('build-package.py','package_archive.py'):
    source=subprocess.check_output(['git','-C',str(R),'show',revision+':freebsd/distribution/'+name])
    assert hashlib.sha256(source).hexdigest()==inputs['packaging_tools']['files'][name]
    (frozen/name).write_bytes(source)
ledger={p.relative_to(frozen).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen.rglob('*') if p.is_file()}
(frozen/'ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
archive=root/'package-inputs-app-refresh.tar.gz'
with tarfile.open(archive,'w:gz') as tar:
    for path in sorted(frozen.rglob('*')):
        if path.is_file():
            data=path.read_bytes();m=tarfile.TarInfo(path.relative_to(frozen).as_posix())
            m.mode=0o600;m.uid=m.gid=0;m.size=len(data);m.mtime=inputs['source_epoch'];tar.addfile(m,io.BytesIO(data))
module=root/'package-update.py';shutil.copyfile('/home/anne/package-update-app-only.py',module)
component={'module':str(module),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),
 'package_inputs':str(archive),'package_inputs_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
 'source_revision':revision,'engine_source_revision':engine_revision,'count':2,'application_version':inputs['manifest']['version'],
 'engine_package_sha256':'4c9cf63db8164b5336d9b779648e75f6bf7dfe61172f8c064dea6275ab66541e',
 'certificate_cli_sha256':cli_sha,'fixture':fixture['work']+'/result.json',
 'application_constructed':False,'engine_rebuilt':False,'installed':False}
(root/'component.json').write_text(json.dumps(component,indent=2)+'\n')
coord=Path('/home/anne/azuracast-stereo-upgrade-coordination.json');state=json.loads(coord.read_text())
state['certificate_app_refresh_component']=component;coord.write_text(json.dumps(state,indent=2)+'\n')
print(json.dumps(component,indent=2))
