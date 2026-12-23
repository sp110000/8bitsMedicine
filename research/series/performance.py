"""Prepare an offline performance track and project MediaPipe face depth into calibrated views."""
import json
from pathlib import Path
import wave

import numpy as np
from scipy.interpolate import LinearNDInterpolator

# Eye midpoint, screen roll in radians, pixel scale per cm, estimated yaw.
VIEWS = {0:(295,295,-.306,26,.52), 1:(243,290,.04,24,0),
         2:(244,279,.19,31,-.10), 4:(211,422,-.05,15,0)}
FPS = 24
CUTS = [(0,0),(95,1),(183,0),(290,1),(384,4),(477,3),(505,2),(589,3),(610,4),(654,5)]
BEATS = [
 (0,-3,1,-2,.1),(.58,1,-2,1,.55),(1.45,4,1,0,.8),(2.35,1,3,-2,.35),
 (3.47,4,-2,2,1),(4,-3,-3,1,.1),(4.6,-1,1,0,.4),(5,1,4,2,.3),
 (5.5,-2,-2,0,.4),(6.45,-4,2,-1,.7),(7.55,2,5,1,.1),
 (8,-4,-3,-2,1),(8.59,-2,1,1,.4),(9.16,4,-2,-2,.6),(9.58,-2,1,1,.85),
 (10.02,2,-1,0,.6),(11.06,4,4,-2,.7),(12,0,-2,1,.2),(12.8,-3,3,1,.2),
 (13.6,-4,1,-1,.8),(14.1,-2,-2,-1,.5),(15.5,4,4,2,.1),
 (16,-2,1,0,.4),(17,2,5,2,.7),(18.14,-2,2,-3,.9),(19.45,3,-3,2,1),
 (20.8,3,3,-2,.4),(21.5,-2,1,-1,.5),(22.4,-3,-2,1,.6),(23.6,1,3,-1,.7),
 (24.02,-5,-3,-3,1),(25.3,0,4,2,.45),(25.9,-5,-3,-2,1),
 (26.55,-2,-1,1,.6),(27.1,-5,-4,-2,.85),(30,0,0,0,0)]
BLINKS = [.41,3.68,5.18,7.24,8.82,11.57,13.7,15.75,17.95,21.97,25.58]

def depths():
    xyz=np.array([line.split()[1:] for line in Path('canonical.obj').read_text().splitlines()
                  if line.startswith('v ')],float)
    if xyz.shape!=(468,3):
        raise ValueError('Expected the 468 vertex MediaPipe canonical model')
    px,py=np.meshgrid(np.arange(470),np.arange(836))
    for view,(x,y,angle,s,yaw) in VIEWS.items():
        X,Y,Z=xyz.T
        U=X*np.cos(yaw)+(Z-3)*np.sin(yaw)
        V=2.66-Y
        loc=np.c_[x+s*(U*np.cos(angle)-V*np.sin(angle)),y+s*(U*np.sin(angle)+V*np.cos(angle))]
        z=LinearNDInterpolator(loc,s*Z,fill_value=0)(px,py)
        from scipy.ndimage import gaussian_filter
        gaussian_filter(z,7).astype('<f4').tofile(f'{view}.depth')

def viseme(p):
    if p[0]=='_': return (.06,0,0)
    if p in ('m','b','B','p','v#'): return (0,0,0)
    return {'a':(.96,0,.1),'e':(.55,0,.55),'i':(.28,0,1),'o':(.68,.8,0),
            'u':(.32,1,0),'w':(.25,1,0),'j':(.25,0,.75),'s':(.14,0,.7),
            'f':(.12,0,.2),'t':(.2,0,.4)}.get(p[0].lower(),(.3,0,.18))

def track(folder='take',starts=None):
    t=(np.arange(720)+.5)/FPS
    views=np.array([i for _,i in CUTS])[np.searchsorted([f for f,_ in CUTS],np.arange(720),side='right')-1]
    pose=np.stack([np.interp(t,*zip(*[(r[0],r[k]) for r in BEATS])) for k in range(1,5)],1)
    from scipy.ndimage import gaussian_filter1d
    pose=gaussian_filter1d(pose,1.25,axis=0)
    blink=np.minimum(1,1.19*np.maximum.reduce([np.exp(-((t-b)/.068)**2) for b in BLINKS]))
    lips=np.zeros((720,3))
    closures=[]
    for i,(start,who,line) in enumerate(json.loads(Path('key.json').read_text())):
        if starts is not None: start=starts[i]
        events=json.loads(Path(f'{folder}/{i}.json').read_text())
        with wave.open(f'{folder}/{i}.wav') as w:
            duration=w.getnframes()/w.getframerate()
        assert events and 0<=events[0][0]<=events[-1][0]<=duration+.002
        for (a,p),(b,_) in zip(events,events[1:]):
            assert b>=a
            active=(t+.027>=start+a)&(t+.027<start+b)
            if not p.startswith('_'):
                assert set(views[active]) <= ({0,4} if who else {1,2}), (line,p)
            lips[active]=viseme(p)
            if p in ('m','b','B','p','v#'):
                closures.append(int((start+(a+b)/2-.012)*FPS))
    lips=gaussian_filter1d(lips,.67,axis=0)
    lips[lips[:,0]<.12,0]=0
    lips[closures]=0
    return np.column_stack((views,lips,pose,blink))

if __name__=='__main__':
    depths()
    np.savetxt('take/track.txt',track(),fmt='%.6f')
