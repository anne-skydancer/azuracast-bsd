from pathlib import Path
import subprocess,json,hashlib,os
r=Path('/repos/azuracast-bsd');c=Path.home()/'.cache/azuracast-qualification/application/milestone11';p=Path('/usr/local/poudriere/ports/default');g=['git','-c','safe.directory='+str(p),'-C',str(p)];head=subprocess.check_output([*g,'rev-parse','HEAD'],text=True).strip();ref=c/'runtime-port-reference'
for path in ['databases/php-redis/Makefile','databases/php-redis/distinfo','devel/php-maxminddb/Makefile','devel/php-maxminddb/distinfo']:
 data=subprocess.check_output([*g,'show',head+':'+path]);out=ref/path;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data);print(path,data.decode()[:2500])
origins=['lang/php85','databases/postgresql18-server','databases/postgresql18-client','databases/valkey','www/nginx','multimedia/ffmpeg@nox11','databases/php-redis@php85','devel/php-maxminddb@php85','databases/php85-pdo','databases/php85-pdo_pgsql','www/php85-session','security/php85-filter','archivers/php85-zip','net/php85-sockets','math/php85-gmp','devel/php85-ffi','ftp/php85-curl','sysutils/php85-fileinfo','graphics/php85-gd','converters/php85-iconv','devel/php85-intl','converters/php85-mbstring','textproc/php85-ctype','textproc/php85-dom','textproc/php85-simplexml','textproc/php85-xml','textproc/php85-xmlreader','textproc/php85-xmlwriter','archivers/php85-zlib','security/php85-sodium','devel/php85-tokenizer']
result={};options=c/'runtime-query-options';options.mkdir(exist_ok=True)
for origin in origins:
 name,_,flavor=origin.partition('@');keys=['PKGNAME','PKGORIGIN','FLAVORS','PORT_OPTIONS','RUN_DEPENDS','LIB_DEPENDS','IGNORE','BROKEN'];cmd=['/usr/bin/make','-C',str(p/name),'__MAKE_CONF=/dev/null','PORT_DBDIR='+str(options),'DEFAULT_VERSIONS=php=8.5 pgsql=18 ssl=base go=1.27','BATCH=yes']+(['FLAVOR='+flavor] if flavor else [])
 for key in keys:cmd+=['-V',key]
 proc=subprocess.run(cmd,capture_output=True,text=True,timeout=30);values=proc.stdout.splitlines();result[origin]={'command':cmd,'exit':proc.returncode,'values':dict(zip(keys,values)),'stderr':proc.stderr};print(origin,proc.returncode, result[origin]['values'].get('PKGNAME'),result[origin]['values'].get('IGNORE'),result[origin]['values'].get('BROKEN'))
(c/'runtime-port-metadata.json').write_text(json.dumps({'ports_commit':head,'origins':result},indent=2)+'\n')
metadata=json.loads((r/'audit/2026-12-05/milestone-11/cached-package-metadata.json').read_text());print('BASELINE_OPTIONS')
for item in metadata:
 if item['name'] in ['php85','postgresql18-server','postgresql18-client','valkey','nginx'] or item['name'].startswith('ffmpeg'):print(item['name'],item['version'],item['options'])
