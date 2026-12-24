"""Validate timing, sound, coverage and optional delivery without external services."""
import re, json, sys, subprocess
import numpy as np, soundfile as sf
from pathlib import Path
from statistics import median
d=Path('scene8')
shots=json.loads((d/'montaje.json').read_text())
lines=(d/'guion.txt').read_text().strip().splitlines()
assert len(shots)==len(lines)
end=0
for i,s in enumerate(shots):
    shot,actor,_=lines[i].split(' ',2)
    assert (int(shot),actor)==(s['shot'],s['who'])
    assert s['start']==end and s['start']<=s['voice']<s['end']
    end=s['end']
    ev=s['events']
    wav=sf.info(d/f'voices/{i}.wav')
    assert abs(ev[-1][-1]-wav.duration)<.001 and wav.duration+s['voice']<=end
    assert all(0<=r[1]<=r[2]<=wav.duration+.0001 for r in ev)
    assert (d/f"scan{shot}.npz").exists()
    assert abs(round(end*24)-end*24)<1e-5
assert set(range(36))==set(s['shot'] for s in shots)
subs=Path('La-Llave-V8.srt').read_text().strip().split('\n\n')
def stamp(x):
    h,m,s,ms=map(int,re.split('[:,]',x))
    return h*3600+m*60+s+.001*ms
last=0
for k,line in enumerate(subs):
    n,span,*words=line.splitlines()
    start,stop=map(stamp,span.split(' --> '))
    assert n==str(k+1) and last<=start<stop<=end and words
    last=stop
assert ' '.join(l.split(' ',2)[2] for l in lines)==' '.join(l.splitlines()[-1] for l in subs)
with sf.SoundFile(d/'mezcla.wav') as f:
    assert f.channels==2 and len(f)==round(end*f.samplerate)
    assert max(np.max(abs(a)) for a in f.blocks(65536))<1
print(len(shots),'shots',len(subs),'captions',round(end*24),'frames',end,'s',median(s['end']-s['start'] for s in shots),'median')
if len(sys.argv)>1:
    video=sys.argv[1]
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',video]))['streams']
    v,a=streams[:2]
    assert v['width']==1280 and v['height']==720 and int(v['nb_frames'])==round(end*24)
    assert abs(float(a['duration'])-end)<.05
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',video,'-f','null','-'],check=True)
    print('Decoded full video and audio')
