"""Validate the entire bounded public failure capsule; never export arbitrary output."""
import json,re

def failure_capsule(stdout):
    if not isinstance(stdout,str) or len(stdout.encode('utf-8'))>2048:
        return None
    try:
        def unique(pairs):
            value={}
            for key,item in pairs:
                if key in value:raise ValueError('Duplicate key')
                value[key]=item
            return value
        value=json.loads(stdout,object_pairs_hook=unique)
    except (ValueError,TypeError):return None
    if not isinstance(value,dict) or set(value)!={'status','diagnostic_contract','stage','code','exception_class','sqlstate'}:return None
    if value['status']!='failed' or value['diagnostic_contract']!='m11-snapshot-failure-v1' or value['code']!='snapshot_failed':return None
    if value['stage'] not in ['protected-files','application-bootstrap','migration-configuration','snapshot-query']:return None
    name=value['exception_class']
    if not isinstance(name,str) or (name not in ['Throwable','RuntimeException','TypeError','Error','JsonException'] and not re.fullmatch(r'Doctrine\\DBAL\\Exception\\[A-Za-z]+Exception',name)):return None
    state=value['sqlstate']
    if state is not None and (not isinstance(state,str) or not re.fullmatch('[A-Z0-9]{5}',state)):return None
    return value
