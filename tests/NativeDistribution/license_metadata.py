"""Read-only actual-metadata fixtures; never runs pkg add or writes a package database."""
from pathlib import Path
import json,os,subprocess,tempfile,hashlib,sys
if os.geteuid()==0:raise SystemExit('Existing unprivileged account only')
r=Path(__file__).resolve().parents[2]
helper=r/'build/qualification/m11-installed/license-snapshot.awk'
source=Path(sys.argv[1]);out=Path(tempfile.mkdtemp(prefix='license-metadata-regression.',dir=Path.home()/'.cache/azuracast-qualification/application/milestone11'))
def canonical(reference,actual):
    a=out/'reference';b=out/'actual'
    a.write_text('\n'.join(reference)+'\n');b.write_text('\n'.join(actual)+'\n')
    result=subprocess.run(['/usr/bin/awk','-f',str(helper),str(a),str(b)],capture_output=True,text=True,env=dict(os.environ,LC_ALL='C'))
    return result.returncode,sorted(result.stdout.splitlines()),result.stderr
archives=json.loads((source/'all-archive-metadata.json').read_text())
installed=json.loads((source/'all-installed-metadata-normalized.json').read_text())
report={'scope':'read-only actual frozen/installed metadata snapshots and native awk; no install or payload verification claim',
    'helper_sha256':hashlib.sha256(helper.read_bytes()).hexdigest(),'cases':{},'bulk':{}}
for name,rows in archives.items():
    code,normalized,error=canonical(rows,rows);assert code==0,(name,error)
    assert normalized==sorted(rows),(name,'archive changed')
    if name in installed:
        code,observed,error=canonical(rows,installed[name]);assert code==0,(name,error)
        before=[line for line in installed[name] if not line.startswith('license|')]
        assert [line for line in observed if not line.startswith('license|')]==sorted(before)
        report['bulk'][name]='exact_after_license_projection' if observed==normalized else 'genuine_other_metadata_drift_preserved'
    else:report['bulk'][name]='not_installed'
reference=(source/'archive-gettext-runtime.metadata').read_text().splitlines()
actual=(source/'installed-gettext-runtime.metadata').read_text().splitlines()
assert canonical(reference,actual)[:2]==(0,sorted(reference))
report['cases']['actual_gettext_exact_after_projection']=True
licenses=[row for row in reference if row.startswith('license|')]
for label,change in [('missing',['license|GPLv3+']),('different',['license|GPLv3+, MIT']),
    ('duplicate',['license|GPLv3+, LGPL21+, GPLv3+']),('malformed_separator',['license|GPLv3+,LGPL21+']),
    ('mixed_grouped',['license|GPLv3+, LGPL21+','license|GPLv3+']),('unknown',['license|GPLv3+, LGPL21+, UNKNOWN'])]:
    candidate=[line for line in actual if not line.startswith('license|')]+change
    assert canonical(reference,candidate)[0]!=0,label
    report['cases']['reject_'+label]=True
for label,ref in [('ambiguous',['license|A, B']),('duplicate',['license|A','license|A']),('empty',['license|'])]:
    assert canonical(['identity|fixture']+ref,['identity|fixture']+ref)[0]!=0,label
    report['cases']['reject_reference_'+label]=True
for change in [('logic','|and','|or'),('payload','2$','changed-checksum-')]:
    label,old,new=change;candidate=[line.replace(old,new) for line in actual]
    code,normalized,_=canonical(reference,candidate)
    assert code==0 and normalized!=sorted(reference),label
    report['cases']['preserve_'+label+'_difference']=True
assert canonical(['identity|fixture'],['identity|fixture','license|'])[:2]==(0,['identity|fixture'])
assert canonical(['identity|fixture','license|A'],['identity|fixture','license|A'])[:2]==(0,['identity|fixture','license|A'])
report['cases']['zero_and_single_licenses']=True
# Tagged native loader uses group_concat, not license identity ordering. Actual zstd
# and freetype metadata above also exercise reversed grouping; do not require SQLite.
joined='LGPL21+, GPLv3+'
candidate=[line for line in actual if not line.startswith('license|')]+['license|'+joined]
assert canonical(reference,candidate)[:2]==(0,sorted(reference))
report['cases']['reversed_identifier_grouping']=True
report['archive_count']=len(archives)
report['counts']={value:list(report['bulk'].values()).count(value) for value in set(report['bulk'].values())}
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(out)
