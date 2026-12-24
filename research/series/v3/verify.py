"""Check deformation, labial closures, delivery and speaker turns."""
from body import Skeleton, FRAMES
from mix import starts, performance
import json,subprocess
import numpy as np

def verify():
    rig=Skeleton('human.obj')
    assert len(rig.bones)==82
    assert np.allclose(rig.weights.sum(1),1)
    for woman in [0,1]:
        for frame in FRAMES:
            pos,joints=rig.pose(frame/24,woman)
            assert np.isfinite(pos).all()
            for side in ['r-','l-']:
                for name in ['shoulder','elbow','upper-leg','knee']:
                    a=side+name
                    b=rig.bones[a][1]
                    assert abs(np.linalg.norm(joints[a][1]-joints[b][1])-np.linalg.norm(rig.j[a]-rig.j[b]))<1e-6
    data=performance.track('v3',starts)
    assert np.allclose(data,np.loadtxt('v3/track.txt'),atol=1e-6)
    n=0
    for i,start in enumerate(starts):
        events=json.load(open(f'v3/{i}.json'))
        for (a,p),(b,_) in zip(events,events[1:]):
            idx=int((start+(a+b)/2-.012)*24)
            if p in ('m','b','p'):
                assert data[idx,1]==0
                n+=1
    print(len(rig.bones),'bones per actor,',n,'bilabial events')
    path='v3/La-Llave-V3.mp4'
    video,audio=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',path]))['streams']
    assert video['nb_frames']=='720' and video['avg_frame_rate']=='24/1'
    assert (video['width'],video['height'])==(720,1280)
    assert audio['channels']==2 and abs(float(audio['duration'])-30)<.025
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',path,'-f','null','-'],check=True)

if __name__=='__main__':verify()
