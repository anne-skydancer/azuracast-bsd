"""M6 real middleware negative/positive controls; reports all probes before failing."""
import json,os,urllib.request,urllib.error

def execute(root,cache,run,env,vendor,f,php,request,rows,sql,listeners,restarted,pool,gateway):
 def mutate(query):return sql('WITH changed AS ('+query+' RETURNING 1) SELECT count(*) FROM changed')
 report=json.loads((run/'direct-security-results.json').read_text())
 s=f['security'];a=f['a']['station_id'];b=f['b']['station_id'];c=f['c']['station_id'];
 def check(name,value,detail=None):
  report[name]={'passed':bool(value),'detail':detail};print(('PASS ' if value else 'FAIL ')+name,flush=True)
 def req(path,body=None,token='view',method=None):return request(path,body,bearer=f['admin'] if token=='admin' else s[token],method=method)
 for station,expected in [(a,200),(b,403)]:
  # Both are private to expose the cross-station fallback.
  mutate(f'UPDATE station SET enable_public_api=false,enable_public_page=false WHERE id={station}')
  status,body=req(f'/api/station/{station}/schedule');check('private_station_'+str(station),status==expected,{'status':status})
 status,body=req(f'/api/station/{a}/profile/edit',token='profile');check('profile_secrets_hidden',status==200 and 'source_pw' not in body.get('frontend_config',{}),{'status':status})
 status,body=req(f'/api/station/{a}/vue/profile',token='view');check('view_profile_secrets_hidden',status==200 and not any(body.get(k) for k in ['frontendAdminPassword','frontendSourcePassword','frontendRelayPassword']),{'status':status})
 status,body=req(f'/api/station/{a}/vue/profile',token='admin');check('broadcast_profile_secrets_available',status==200 and bool(body.get('frontendSourcePassword')),{'status':status})
 before=rows(f'SELECT frontend_config FROM station WHERE id={a}')[0]
 status,body=req(f'/api/station/{a}/profile/edit',{'frontend_config':{'source_pw':'UNAUTHORIZED-M6-CANARY'},'name':'Allowed profile name'},'profile','PUT')
 check('profile_sensitive_write_denied',rows(f'SELECT frontend_config FROM station WHERE id={a}')[0]==before,{'status':status})
 # Restore only fixture state so each reproduction is independent.
 mutate(f"UPDATE station SET frontend_config='{json.dumps(before['frontend_config'])}'::json WHERE id={a}")
 status,body=req(f'/api/station/{a}/profile/edit',{'name':'Allowed profile name'},'profile','PUT');check('profile_name_allowed',status==200 and rows(f'SELECT name FROM station WHERE id={a}')[0]['name']=='Allowed profile name',{'status':status})
 mount=s['mount_id'];before=rows(f'SELECT intro_path,frontend_config FROM station_mounts WHERE id={mount}')[0]
 status,body=req(f'/api/station/{a}/mount/{mount}',{'intro_path':'icecast.xml','frontend_config':'<hidden>unauthorized</hidden>'},'mount','PUT')
 after=rows(f'SELECT intro_path,frontend_config FROM station_mounts WHERE id={mount}')[0];check('mount_sensitive_write_denied',before==after,{'status':status})
 mutate(f'UPDATE station_mounts SET intro_path=NULL,frontend_config=NULL WHERE id={mount}')
 status,body=req(f'/api/station/{a}/mount/{mount}',{'display_name':'Allowed mount name'},'mount','PUT');check('mount_name_allowed',status==200,{'status':status})
 for name,station in [('same',a),('foreign',b),('shared',c)]:
  before=rows('SELECT count(*) n FROM podcast')[0]['n'];status,body=req(f'/api/station/{a}/podcasts',{'title':'Security '+name,'description':'Private test','explicit':False,'language':'en','author':'Private qualification','email':'podcast@security.invalid','source':'playlist','playlist_id':f[{'same':'a','foreign':'b','shared':'c'}[name]]['playlist_id']},'podcast')
  count=rows('SELECT count(*) n FROM podcast')[0]['n'];check('podcast_'+name,status==200 and count==before+1 if name in ['same','shared'] else status in [400,403,422] and count==before,{'status':status,'before':before,'after':count})
 before=rows('SELECT count(*) n FROM relays')[0]['n'];status,body=req('/api/internal/relays',{'base_url':'https://relay.security.invalid','name':'Unauthorized','nowplaying':{}},'view');check('relay_mutation_denied',status==403 and rows('SELECT count(*) n FROM relays')[0]['n']==before,{'status':status})
 for name,station,expected in [('own',a,200),('foreign',b,403)]:
  media=f['a' if name=='own' else 'b']['media'][0]['unique_id'];status,body=req(f'/api/station/{station}/waveform/{media}',{'data':[0,1,0]},'media');check('waveform_'+name,status==expected,{'status':status})
 status,body=req(f'/api/station/{a}/requests?sort=title&sortOrder=INVALID','' if False else None,'view');check('sort_order_bounded',status==200,{'status':status})
 # Additional real middleware controls preserve valid operations and inspect denied state changes.
 status,body=request(f'/api/station/{a}/schedule');check('private_station_anonymous_denied',status in [401,403],{'status':status})
 status,body=request(f'/api/station/{b}/request/{f['b']['media'][0]['unique_id']}',bearer=s['view']);check('foreign_request_denied',status==403,{'status':status})
 before=rows(f'SELECT timezone FROM station WHERE id={a}')[0]
 status,body=req(f'/api/station/{a}/profile/edit',{'timezone':'UTC"\n[program:UNAUTHORIZED]'},'profile','PUT');check('timezone_input_denied',status==400 and rows(f'SELECT timezone FROM station WHERE id={a}')[0]==before,{'status':status})
 status,body=req(f'/api/station/{a}/profile/edit',{'timezone':'Pacific/Auckland'},'profile','PUT');check('timezone_valid_allowed',status==200 and rows(f'SELECT timezone FROM station WHERE id={a}')[0]['timezone']=='Pacific/Auckland',{'status':status})
 for name,value,expected in [('invalid','../../foreign/media',400),('valid','dj.valid-1',200),('unicode','DJ Éireann 1',200)]:
  before=rows('SELECT count(*) n FROM station_streamers')[0]['n'];status,body=req(f'/api/station/{a}/streamers',{'streamer_username':value,'streamer_password':'private-valid-password'},'streamer');after=rows('SELECT count(*) n FROM station_streamers')[0]['n'];check('streamer_'+name,status==expected and after==before+(name in ['valid','unicode']),{'status':status,'before':before,'after':after})
 status,body=req('/api/internal/relays',{'base_url':'https://relay.security.invalid','name':'Authorized','nowplaying':{}},'admin');check('relay_admin_allowed',status==200,{'status':status})
 status,body=req(f'/api/station/{a}/requests?page=999999',token='view');check('pagination_out_of_range_bounded',status==200,{'status':status})
 # Inspect downloads as raw bytes; no substituted application callback or response.
 def raw(path,token='media'):
  headers={'Authorization':'Bearer '+s[token],'User-Agent':'Mozilla/5.0'}
  req_=urllib.request.Request('http://127.0.0.1:'+env['SLICE_HTTP_PORT']+path,headers=headers)
  try:
   with urllib.request.urlopen(req_,timeout=15) as result:return result.status,result.read().decode(errors='replace')
  except urllib.error.HTTPError as error:return error.code,error.read().decode(errors='replace')
 media=f['a']['media'][0]['media_id'];mutate(f"UPDATE station_media SET title='=M6_FORMULA(1)',artist='Allowed artist' WHERE id={media}")
 status,csv=raw(f'/api/station/{a}/files/bulk');check('csv_formula_escaped',status==200 and "'=M6_FORMULA(1)" in csv,{'status':status})
 # The public PLS output must not turn a display value into another entry.
 mutate(f"UPDATE station SET enable_public_page=true WHERE id={a}")
 mutate(f"UPDATE station_mounts SET display_name=E'Allowed\\nFile99=https://injected.invalid/' WHERE id={mount}")
 status,pls=raw('/public/life_a/playlist.pls');check('pls_line_injection_blocked',status==200 and '\nFile99=' not in pls,{'status':status})
 status,body=req('/api/admin/settings',{'filter_local_user_urls':False},'view','PUT');check('local_policy_requires_admin',status==403 and rows('SELECT filter_local_user_urls FROM settings')[0]['filter_local_user_urls'] is True,{'status':status})
 status,body=req('/api/admin/settings',{'filter_local_user_urls':False},'admin','PUT');check('local_policy_admin_can_configure',status==200 and rows('SELECT filter_local_user_urls FROM settings')[0]['filter_local_user_urls'] is False,{'status':status})
 req('/api/admin/settings',{'filter_local_user_urls':True},'admin','PUT')
 public='http://127.0.0.1:'+os.environ['M6_PUBLIC_HTTP_PORT']
 for name,path in [('sftp_event','/api/internal/sftp-event'),('sftp_auth','/api/internal/sftp-auth'),('engine',f'/api/internal/{a}/engine/feedback')]:
  before=rows('SELECT count(*) n FROM song_history')[0]['n'];request_=urllib.request.Request(public+path,data=b'{}',headers={'Content-Type':'application/json','X-Engine-Api-Key':f['a']['key'],'X-Forwarded-Host':'localhost','IS_INTERNAL':'1'})
  try:
   with urllib.request.urlopen(request_,timeout=10) as result:status=result.status
  except urllib.error.HTTPError as error:status=error.code
  check('public_internal_boundary_'+name,status==403 and rows('SELECT count(*) n FROM song_history')[0]['n']==before,{'status':status})
 (run/'security-results.json').write_text(json.dumps(report,indent=2)+'\n')
 if os.environ.get('M6_REPRODUCE')=='1':assert any(not x['passed'] for x in report.values());print('REPRODUCED security boundary failures',flush=True)
 else:assert all(x['passed'] for x in report.values()),[k for k,v in report.items() if not v['passed']]




