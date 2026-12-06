"""Prepare native runtime ports inputs; no package construction or installation."""
from pathlib import Path
import json,hashlib,subprocess,shutil,io,gzip,tarfile
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';ports=Path('/usr/local/poudriere/ports/default');tree='a30068d7f5bed23d68a3fdf398fa4cae82498cdc';g=['git','-c','safe.directory='+str(ports),'-C',str(ports)];assert subprocess.check_output([*g,'rev-parse','HEAD'],text=True).strip()==tree
overlay=r/'build/ports/m11-runtime-overlay'
if overlay.exists():
 assert not (overlay/'runtime-inputs.json').exists(),'Completed frozen inputs must not be overwritten.'
 allowed={'PORTS-COPYRIGHT','runtime-origins','m11runtime-make.conf','net/centrifugo/Makefile','net/centrifugo/pkg-descr','net/centrifugo/distinfo'}
 allowed.update('audio/icecast-azuracast/'+str(p.relative_to(r/'build/ports/m11-overlay/audio/icecast-azuracast')) for p in (r/'build/ports/m11-overlay/audio/icecast-azuracast').rglob('*') if p.is_file())
 assert all(not p.is_symlink() and (not p.is_file() or str(p.relative_to(overlay)) in allowed) for p in overlay.rglob('*'))
else:overlay.mkdir(parents=True)
if not (overlay/'audio/icecast-azuracast').exists():shutil.copytree(r/'build/ports/m11-overlay/audio/icecast-azuracast',overlay/'audio/icecast-azuracast')
shutil.copyfile(r/'build/ports/m11-overlay/PORTS-COPYRIGHT',overlay/'PORTS-COPYRIGHT')
source=json.loads((c/'centrifugo-port-source-inputs.json').read_text());go_sum=hashlib.sha256((c/'build-centrifugo/go.sum').read_bytes()).hexdigest();cent=overlay/'net/centrifugo';cent.mkdir(parents=True,exist_ok=True)
make='''PORTNAME=\tcentrifugo
DISTVERSIONPREFIX=\tv
DISTVERSION=\t6.10.4
CATEGORIES=\tnet

MAINTAINER=\tports@FreeBSD.org
COMMENT=\tReal-time messaging server (AzuraCast native candidate)
WWW=\t\thttps://centrifugal.dev/

LICENSE=\tAPACHE20
LICENSE_FILE=\t${WRKSRC}/LICENSE

USES=\t\tgo:1.27,modules
GO_MODULE=\tgithub.com/centrifugal/centrifugo/v6
GO_TARGET=\t.:centrifugo
CGO_ENABLED=\t0
GO_LDFLAGS=\t-X github.com/centrifugal/centrifugo/v6/internal/build.Version=${DISTVERSION} \\
\t\t-X github.com/centrifugal/centrifugo/v6/internal/build.ReleaseTime=1796065979

PLIST_FILES=\tbin/centrifugo

# The published module zip was compared file-for-file with preserved commit
# 92e02bd5ef29d2684f41c40e9e5bd8cac2865575. Refuse dependency-file drift.
pre-build:
\t@test "$$(${SHA256} -q ${WRKSRC}/go.mod)" = "@MOD_SHA@"
\t@test "$$(${SHA256} -q ${WRKSRC}/go.sum)" = "@SUM_SHA@"

# Version stamping is part of the upstream release recipe, not a source patch.
post-build:
\t@${GO_WRKDIR_BIN}/centrifugo version | ${GREP} -F "Centrifugo v${DISTVERSION} (Go version:"

.include <bsd.port.mk>
'''.replace('@MOD_SHA@',source['go_mod_sha256']).replace('@SUM_SHA@',go_sum)
(cent/'Makefile').write_text(make)
(cent/'pkg-descr').write_text('Centrifugo provides real-time delivery for AzuraCast now-playing updates.\nThis native build uses the preserved upstream source and release-version\nlinker variables. It installs no competing standalone service owner.\nApplication integration is controlled by the existing azuractl lifecycle.\n')
subdir='go/net_centrifugo/centrifugo-v6.10.4';dist='TIMESTAMP = '+str(source['release_epoch'])+'\n'
for name,item in source['files'].items():dist+='SHA256 ('+subdir+'/'+name+') = '+item['sha256']+'\nSIZE ('+subdir+'/'+name+') = '+str(item['size'])+'\n'
(cent/'distinfo').write_text(dist)
initial=json.loads((c/'runtime-port-metadata.json').read_text());origins=list(initial['origins'])+['audio/icecast-azuracast','ftp/sftpgo','archivers/zstd','net/centrifugo']
(overlay/'runtime-origins').write_text('\n'.join(origins)+'\n')
reference=json.loads((r/'audit/2026-12-05/milestone-11/cached-package-metadata.json').read_text());baselines={x['origin']:x for x in reference if x['name'] in ['php85','nginx','postgresql18-server','postgresql18-client','valkey']}
profile=['# M11 runtime candidate profile: only this Poudriere set. No install/activation.',
 'DEFAULT_VERSIONS= php=8.5 pgsql=18 ssl=base go=1.27','BATCH= yes']
unavailable={}
for origin,item in baselines.items():
 cmd=['/usr/bin/make','-C',str(ports/origin),'__MAKE_CONF=/dev/null','DEFAULT_VERSIONS=php=8.5 pgsql=18 ssl=base go=1.27','-V','ALL_OPTIONS','-V','OPTIONS_NAME'];out=subprocess.check_output(cmd,text=True).splitlines();allowed=set(out[0].split());name=out[1];old=item['options'];unavailable[origin]=[key for key in old if key not in allowed]
 for selection,flag in [('on','SET_FORCE'),('off','UNSET_FORCE')]:
  chosen=[key for key,value in old.items() if value==selection and key in allowed]
  if chosen:profile.append(name+'_'+flag+'= '+' '.join(sorted(chosen)))
profile += ['multimedia_ffmpeg_SET_FORCE+= LAME OPUS VORBIS']
(overlay/'m11runtime-make.conf').write_text('\n'.join(profile)+'\n')
options=c/'runtime-query-options';keys=['PKGNAME','PKGORIGIN','FLAVORS','PORT_OPTIONS','ALL_OPTIONS','RUN_DEPENDS','LIB_DEPENDS','USE_PHP','IGNORE','BROKEN','DIST_SUBDIR','DISTFILES','GO_MODVERSION','GO_LDFLAGS','GO_PORT'];record={}
for origin in origins:
 name,_,flavor=origin.partition('@');path=overlay/name if (overlay/name).exists() else ports/name
 cmd=['/usr/bin/make','-C',str(path),'PORTSDIR='+str(ports),'__MAKE_CONF='+str(overlay/'m11runtime-make.conf'),'PORT_DBDIR='+str(options),'BATCH=yes']+(['FLAVOR='+flavor] if flavor else [])
 for key in keys:cmd+=['-V',key]
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=30);values=dict(zip(keys,p.stdout.splitlines()));assert p.returncode==0 and not values['IGNORE'] and not values['BROKEN'],(origin,p.stdout,p.stderr)
 record[origin]={'command':cmd,'exit':p.returncode,'values':values,'stderr':p.stderr};print(origin,values['PKGNAME'])
assert record['net/centrifugo']['values']['DIST_SUBDIR']==subdir,record['net/centrifugo']
assert record['net/centrifugo']['values']['GO_MODVERSION']=='v6.10.4'
assert record['net/centrifugo']['values']['GO_PORT']=='lang/go127'
assert {'CLI','FPM'}<=set(record['lang/php85']['values']['PORT_OPTIONS'].split())
assert {'LAME','OPUS','VORBIS'}<=set(record['multimedia/ffmpeg@nox11']['values']['PORT_OPTIONS'].split())
# Check that the selected package roots satisfy every declared PHP extension.
composer=json.loads((r/'composer.json').read_text());extensions=[name[4:].lower() for name in composer['require'] if name.startswith('ext-')]
providers={'pdo':'databases/php85-pdo','ctype':'textproc/php85-ctype','curl':'ftp/php85-curl','ffi':'devel/php85-ffi','fileinfo':'sysutils/php85-fileinfo','gd':'graphics/php85-gd','iconv':'converters/php85-iconv','intl':'devel/php85-intl','json':'lang/php85 (built-in)','libxml':'lang/php85 (built-in with native XML stack)','maxminddb':'devel/php-maxminddb@php85','mbstring':'converters/php85-mbstring','pdo_pgsql':'databases/php85-pdo_pgsql','redis':'databases/php-redis@php85','simplexml':'textproc/php85-simplexml','xml':'textproc/php85-xml','xmlreader':'textproc/php85-xmlreader','xmlwriter':'textproc/php85-xmlwriter'}
assert set(extensions)<=set(providers)
matrix={key:providers[key] for key in extensions}
manifest={'base_ports_commit':tree,'qualification_source_baseline':'d6fe04f042c88dc5c97b941fa1b958a9be4b2ab7','origins':origins,'effective_metadata':record,'php_extension_provider_matrix':matrix,'baseline_options_without_current_selector':unavailable,'candidate_deviations':{'valkey':'9.2.1 candidate versus accepted9.1.3_1. Build input only; security/compatibility/native regression gate before adoption. Existing baseline untouched.','nginx':'1.30.8_5,3 candidate versus accepted1.30.8_1,3; core version retained, port revision differs.','ffmpeg':'Official nox11 flavor of9.0.2_5,1. LAME/OPUS/VORBIS forced; actual encoder/HLS/native listener qualification required.','centrifugo':'6.10.4 with upstream Version/ReleaseTime linker fields. Previous candidate reported0.0.0. Build-time version gate prepared, not yet executed.'},'centrifugo_source':source,'centrifugo_go_sum_sha256':go_sum,'system_packages_modified':False,'package_construction_executed':False,'ready_for_production':False}
(overlay/'runtime-inputs.json').write_text(json.dumps(manifest,indent=2)+'\n')
(overlay/'README').write_text('M11 runtime candidate ports inputs only. No package is installed or service enabled.\n\nUse the pinned base ports commit and this set-specific make.conf. Preserve the previous m11deps repository and installed evidence. The custom Icecast port is copied unchanged; Centrifugo is packaged from the exact published module matching the preserved commit with upstream release-version variables. No standalone Centrifugo rc owner is added.\n\nValkey9.2.1 is an explicitly unqualified candidate, not a silent replacement of accepted9.1.3. nginx port revision and FFmpeg nox11 flavor deviations also require qualification. All existing dependency/security and functional gates remain.\n\nMain PHP application/vendor/frontend payloads, engine/helper source packaging, installed bootstrap/service/TLS wiring and root-owned installation procedures remain separate engineering work. This tree is not a complete AzuraCast distribution.\n')
files={str(p.relative_to(overlay)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(overlay.rglob('*')) if p.is_file()}
def archive():
 out=io.BytesIO()
 with gzip.GzipFile(fileobj=out,mode='wb',mtime=0,filename='') as gz:
  with tarfile.open(fileobj=gz,mode='w') as tf:
   for name in sorted(files):
    data=(overlay/name).read_bytes();info=tarfile.TarInfo(name);info.size=len(data);info.uid=info.gid=0;info.uname='root';info.gname='wheel';info.mtime=0;info.mode=0o644;tf.addfile(info,io.BytesIO(data))
 return out.getvalue()
data=archive();assert data==archive();target=c/'m11-runtime-overlay-v1.tar.gz';target.write_bytes(data);bundle={'archive':str(target),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'files':files,'two_generations_identical':True,'package_build_executed':False}
(c/'runtime-overlay-bundle.json').write_text(json.dumps(bundle,indent=2)+'\n');print(json.dumps(bundle,indent=2))
