"""Run inside the private take directory after bash render.sh."""
import json
from pathlib import Path
import subprocess
import numpy as np
from performance import FPS, track

def check():
    data=track()
    assert data.shape==(720,9) and np.isfinite(data).all()
    assert data[:,8].max()==1 and np.ptp(data[:,4])>5
    count=0
    for i,(start,who,_) in enumerate(json.loads(Path('key.json').read_text())):
        marks=json.loads(Path(f'take/{i}.json').read_text())
        for (a,p),(b,_) in zip(marks,marks[1:]):
            if p in ('m','p','b','B','v#'):
                idx=int((start+(a+b)/2-.012)*FPS)
                assert data[idx,1]==0,(i,p,idx)
                count+=1
    assert count>0
    filename='take/La-Llave-V2.mp4'
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json',
                       '-show_streams',filename]))['streams']
    video,audio=streams
    assert video['nb_frames']=='720' and video['avg_frame_rate']=='24/1'
    assert (video['width'],video['height'])==(720,1280)
    assert audio['codec_type']=='audio' and abs(float(audio['duration'])-30)<.025
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',filename,'-f','null','-'],check=True)
    print('OK',count,'bilabial controls, 720 frames, 30 seconds')
if __name__=='__main__':
    check()
