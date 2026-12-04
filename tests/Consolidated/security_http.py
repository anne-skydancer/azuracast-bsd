"""Targeted actual-middleware API key authority tests; no broadcast assertion substitution."""
import json,os

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 s=f['security'];report={}
 def count():return rows('SELECT COUNT(*) AS n FROM api_keys')[0]['n']
 before=count();status,body=request('/api/admin/api-keys',{'user':s['super_user_id'],'comment':'negative authority qualification'},bearer=s['operator_token']);after=count();report['superuser_key_denied']={'passed':status==403 and after==before,'status':status,'before':before,'after':after,'response_has_generated_key':isinstance(body,dict) and bool(body.get('key'))}
 if status==200:request('/api/admin/api-key/'+str(body['id']),bearer=f['admin'],method='DELETE')
 before=count();status,body=request('/api/admin/api-keys',{'user':s['operator_id'],'comment':'permitted own key'},bearer=s['operator_token']);report['operator_own_key_allowed']={'passed':status==200 and count()==before+1,'status':status}
 before=count();status,body=request('/api/admin/api-keys',{'user':s['super_user_id'],'comment':'permitted administrator key'},bearer=f['admin']);report['superuser_delegation_allowed']={'passed':status==200 and count()==before+1,'status':status}
 before=count();status,body=request('/api/admin/api-keys',{'user':'missing@qualification.invalid','comment':'invalid target'},bearer=s['operator_token']);report['unknown_user_no_mutation']={'passed':status==404 and count()==before,'status':status}
 before=count();status,body=request('/api/admin/api-keys',{'user':s['operator_id']},method='POST');report['anonymous_no_mutation']={'passed':status in [401,403] and count()==before,'status':status}
 (run/'security-results.json').write_text(json.dumps(report,indent=2)+'\n')
 expected=os.environ.get('CONSOLIDATED_EXPECT_VULNERABLE')=='1'
 if expected:assert not report['superuser_key_denied']['passed'] and report['superuser_key_denied']['status']==200,report;print('REPRODUCED higher-privilege key issuance through actual middleware',flush=True)
 else:assert all(v['passed'] for v in report.values()),report;print('PASS targeted API key authority and unchanged legitimate operations',flush=True)
