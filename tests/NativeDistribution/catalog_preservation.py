"""Exercise the actual frozen-job comparison using captured production fingerprints."""
from pathlib import Path
import ast,copy,hashlib,json
root=Path(__file__).resolve().parents[2]
source=root/'build/operations/public-radio/host-template.py.in'
comparison=root/'audit/2026-12-08/milestone-11/catalog-growth-repair/comparison.json'
captured=json.loads(comparison.read_text())
tree=ast.parse(source.read_text())
function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='preservation_comparison')
namespace={'hashlib':hashlib,'json':json}
exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),namespace)
compare=namespace['preservation_comparison']
def snapshot(ids):
    tables={key:copy.deepcopy(value['before']) for key,value in captured['catalog'].items()}
    tables['station_media']={'count':len(ids),'sha256':hashlib.sha256(json.dumps([{'id':n} for n in ids],separators=(',',':')).encode()).hexdigest()}
    return {'catalog':tables,'media_table':'station_media','media_ids':ids,
            'identity_files':{key:copy.deepcopy(value['before']) for key,value in captured['identity_files'].items()},
            'other_environment_sha256':'unchanged-fixture-environment','tls_identity_files':{'certificate':'before'}}
before=snapshot(list(range(1,2173)));after=snapshot(list(range(1,2174)))
assert before['catalog']['station_media']==captured['catalog']['station_media']['before']
assert after['catalog']['station_media']==captured['catalog']['station_media']['after']
assert compare(before,after)['matched'] and compare(before,after)['added_media_ids_sample']==[2173]
assert not compare(before,snapshot(list(range(2,2174))))['matched']
assert compare(snapshot([1,3]),snapshot([1,2,3]))['matched']
assert not compare(snapshot([1,3]),snapshot([1,4]))['matched']
for table in ['station_playlist_media','station_playlists','station','users']:
    bad=copy.deepcopy(after);bad['catalog'][table]={'count':1,'sha256':'f'*64}
    assert not compare(before,bad)['matched']
for field in ['identity_files','other_environment_sha256']:
    bad=copy.deepcopy(after);bad[field]={} if field=='identity_files' else 'changed'
    assert not compare(before,bad)['matched']
for invalid in ['duplicate','fingerprint','count']:
    bad=copy.deepcopy(after)
    if invalid=='duplicate':bad['media_ids'].append(1)
    elif invalid=='fingerprint':bad['catalog']['station_media']['sha256']='0'*64
    else:bad['catalog']['station_media']['count']=True
    assert not compare(before,bad)['matched']
bad=copy.deepcopy(after);bad['tls_identity_files']={'certificate':'imported'}
assert compare(before,bad)['matched']
print(json.dumps({'status':'passed','captured_growth_accepted':True,'existing_media_removal_rejected':True,
    'same_count_replacement_rejected':True,'out_of_order_concurrent_addition_accepted':True,
    'all_other_protected_assertions_preserved':True,'invalid_snapshots_rejected':True},indent=2))
