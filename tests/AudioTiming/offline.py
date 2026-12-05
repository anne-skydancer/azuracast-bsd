"""Deterministic PCM/resampling/transition counts without real-time playback."""
import argparse,hashlib,json,math,platform,struct,subprocess,wave
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('engine',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert platform.system()=='FreeBSD';a.output.mkdir(parents=True,exist_ok=True);results=[]
def fixture(name,rate,channels,frames,value=None):
 path=a.output/(name+'.wav')
 with wave.open(str(path),'wb') as f:
  f.setparams((channels,2,rate,0,'NONE','not compressed'));data=bytearray()
  for i in range(frames):
   x=int((value if value is not None else .25*math.sin(2*math.pi*330*i/rate))*32768)
   data.extend(struct.pack('<h',x)*channels)
  f.writeframes(data)
 return path

def pcm(path):
 data=path.read_bytes();pos=12;channels=rate=bits=0
 while pos+8<=len(data):
  kind,size=struct.unpack_from('<4sI',data,pos);body=data[pos+8:pos+8+size]
  if kind==b'fmt ':_,channels,rate,_,_,bits=struct.unpack_from('<HHIIHH',body)
  if kind==b'data':return len(body)//(channels*bits//8),channels,rate,body
  pos+=8+size+(size&1)
 raise AssertionError('No PCM data')

cases=[(8000,1,1),(11025,2,17),(22050,1,1023),(32000,2,1025),(44100,1,44117),(47999,2,49153),(48000,1,48017),(88200,2,88217),(96000,1,96001),(32000,1,60*32000+137)]
reference=fixture('tail',44100,2,173,.125)
for rate,channels,frames in cases:
 src=fixture(f'source-{rate}-{channels}-{frames}',rate,channels,frames);dest=a.output/(src.stem+'-decoded.wav');cmd=[str(a.engine),'--crossfade-test',str(src),str(reference),'--duration','0','--mode','disabled','--output',str(dest)];subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 count,outchannels,outrate,_=pcm(dest);expected=(frames*44100+rate//2)//rate+173;assert(count,outchannels,outrate)==(expected,2,44100),(rate,count,expected)
 results.append({'case':'resample','source_rate':rate,'source_channels':channels,'source_frames':frames,'output_frames':count,'expected_frames':expected,'passed':True,'command':cmd})
old=fixture('boundary-old',44100,2,101,.125);new=fixture('boundary-new',44100,2,73,.375)
for mode,duration,expected,offset in [('disabled',.01,174,101),('normal',0,174,101),('normal',44/44100,130,57)]:
 dest=a.output/f'boundary-{mode}-{duration}.wav';cmd=[str(a.engine),'--crossfade-test',str(old),str(new),'--duration',str(duration),'--mode',mode,'--output',str(dest)];subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);count,_,_,data=pcm(dest);assert count==expected,(mode,count,expected)
 values=struct.unpack('<'+'f'*(len(data)//4),data);assert all(x==.125 for x in values[:offset*2])
 if mode=='disabled' or duration==0:assert all(x==.375 for x in values[offset*2:])
 else:assert abs(values[(offset+1)*2]-(.125*43/44+.375/44))<1e-6
 results.append({'case':'transition','mode':mode,'fade_seconds':duration,'output_frames':count,'incoming_gain_offset_frames':offset,'first_nonzero_gain_frame':offset+(duration>0 and mode!='disabled'),'passed':True,'command':cmd})
(a.output/'results.json').write_text(json.dumps({'engine_sha256':hashlib.sha256(a.engine.read_bytes()).hexdigest(),'cases':results,'longest_fixture_seconds':60+137/32000,'equivalent_real_time_run_performed':False},indent=2)+'\n');print('PASS',len(results),'decoded PCM rate/channel/frame/transition cases')
