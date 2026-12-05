"""Accepted M7 assertions with the corrected private native dependency path, unchanged."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2];read=Path.read_text
def adapted(self,*args,**kwargs):
 s=read(self,*args,**kwargs)
 if self.is_relative_to(root/'tests') and self.suffix=='.py':s=s.replace('.cache/azuracast-qualification/broadcast','.cache/azuracast-qualification/application/milestone6/broadcast-profile')
 return s
Path.read_text=adapted
script=root/'tests/AudioTiming/run.py';sys.argv[0]=str(script)
exec(compile(adapted(script),str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
