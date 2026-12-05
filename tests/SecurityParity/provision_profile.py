"""Build a corrected disposable native profile without installing system packages.

Python backports: https://github.com/python/cpython/pull/143924 and /143922.
Zstandard: official v1.6.0 release; release SHA pinned below.
This preserves the input runtime and refuses an existing output directory.
"""
from pathlib import Path
import argparse,urllib.request,hashlib,subprocess,shutil,json,os,types,platform
parser=argparse.ArgumentParser();parser.add_argument('cache',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args()
if platform.system()!='FreeBSD' or os.getuid()==0:raise SystemExit('Use the unprivileged native qualification account')
base=args.cache.resolve();out=args.output.resolve();repo=Path(__file__).resolve().parents[2]
if out.exists() or out==repo or out.is_relative_to(repo) or out==base or base.is_relative_to(out):raise SystemExit('Use a new private output outside the checkout and input runtime')
out.mkdir(parents=True,mode=0o700);d=out/'dependencies';d.mkdir();profile=out/'profile';profile.mkdir()
shutil.copytree(base/'runtime',profile/'runtime',symlinks=True)
url='https://github.com/meta/zstd/releases/download/v1.6.0/zstd-1.6.0.tar.gz'
for name,source in [('zstd-1.6.0.tar.gz',url),('zstd-1.6.0.tar.gz.sha256',url+'.sha256')]:
 if not (d/name).exists():(d/name).write_bytes(urllib.request.urlopen(source,timeout=60).read())
expected='2ba599ae2a257976278e7e71e998433a387bfd18aa7b78678229fd5d84f5e9b8';assert (d/'zstd-1.6.0.tar.gz.sha256').read_text().split()[0]==expected;assert hashlib.sha256((d/'zstd-1.6.0.tar.gz').read_bytes()).hexdigest()==expected
source=d/'zstd-1.6.0'
if not source.exists():subprocess.run(['tar','-xzf',d/'zstd-1.6.0.tar.gz','-C',d],check=True)
with (d/'zstd-build.txt').open('w') as log:
 for command in [['gmake','-j4'],['gmake','-C','lib','install','PREFIX='+str(profile/'runtime/usr/local')],['gmake','-C','programs','install','PREFIX='+str(profile/'runtime/usr/local')]]:
  print('RUN',command,flush=True);subprocess.run(command,cwd=source,stdout=log,stderr=subprocess.STDOUT,check=True)
print('BUILT zstd',expected,flush=True)

lib=profile/'runtime/usr/local/lib/python3.12';records=[]
for name in ['poplib.py','imaplib.py']:
 p=lib/name;original=p.read_text();s=original
 if name=='poplib.py':
  old='        line = bytes(line, self.encoding)\n        self._putline(line)';new="        line = bytes(line, self.encoding)\n        if re.search(b'[\\x00-\\x1F\\x7F]', line):\n            raise ValueError('Control characters not allowed in commands')\n        self._putline(line)"
 else:
  old="            data = data + b' ' + arg";new="            if re.search(b'[\\x00-\\x1F\\x7F]', arg):\n                raise ValueError('Control characters not allowed in commands')\n            data = data + b' ' + arg"
 assert s.count(old)==1;s=s.replace(old,new);p.write_text(s)
 import difflib
 (d/(name+'.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/Lib/'+name,tofile='b/Lib/'+name)))
 def load(text,suffix):
  m=types.ModuleType(name[:-3]+suffix);exec(compile(text,name,'exec'),m.__dict__);return m
 def test(module,command):
  output=[]
  if name=='poplib.py':
   obj=module.POP3.__new__(module.POP3);obj.encoding='UTF-8';obj._debugging=0;obj._putline=lambda data:output.append(data);call=lambda:obj._putcmd(command)
  else:
   obj=module.IMAP4.__new__(module.IMAP4);obj.state='NONAUTH';obj.literal=None;obj.untagged_responses={};obj.is_readonly=False;obj._encoding='utf-8';obj._new_tag=lambda:b'A001';obj.debug=0;obj._log=lambda x:None;obj.send=lambda data:output.append(data);call=lambda:obj._command('LOGIN',command,'pass')
  try:call();return {'rejected':False,'sent':bool(output)}
  except ValueError:return {'rejected':True,'sent':bool(output)}
 before=load(original,'_before');after=load(s,'_after');bad='user\r\nUNAUTHORIZED';baseline=test(before,bad);assert not baseline['rejected'] and baseline['sent'];results=[]
 for value in list(range(32))+[127]:
  result=test(after,'user'+chr(value)+'injected');assert result['rejected'] and not result['sent'];results.append(result)
 valid=test(after,'valid.user');assert not valid['rejected'] and valid['sent'];records.append({'module':name,'original_sha256':hashlib.sha256(original.encode()).hexdigest(),'patched_sha256':hashlib.sha256(s.encode()).hexdigest(),'before':baseline,'rejected_control_cases':len(results),'valid_command':valid})
for name in ['php.ini','icu-data-path.so']:shutil.copy2(base/name,profile/name)
shutil.copytree(base/'php-conf',profile/'php-conf',dirs_exist_ok=True);(profile/'bin').mkdir(exist_ok=True)
s=(base/'bin/php').read_text().replace(str(base),str(profile));(profile/'bin/php').write_text(s);(profile/'bin/php').chmod(0o755)
(d/'python-backport-results.json').write_text(json.dumps(records,indent=2)+'\n')
print('PASS Python original injection reproduction, 66 denied control commands and two legitimate commands')
env=dict(os.environ,LD_LIBRARY_PATH=str(profile/'runtime/usr/local/lib'))
print(subprocess.check_output([profile/'runtime/usr/local/bin/zstd','--version'],env=env,text=True))
