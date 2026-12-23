"""Rescore and mix at 48 kHz with short corridor reflections."""
from pathlib import Path
import json, sys
import numpy as np
from scipy.io import wavfile
from scipy import signal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import performance
starts=[1.28,4.4,8.15,12.85,16.9,21.4,25.7]
S=48000
rng=np.random.default_rng(859)
def filt(x,l,h):
    return signal.sosfilt(signal.butter(2,[l,h],fs=S,btype='bandpass',output='sos'),x)
def noise(n,lo,hi):
    x=filt(rng.normal(size=n),lo,hi)
    return x/x.std()
def tc(x):
    m=round(x*1000)
    return f'00:00:{m//1000:02},{m%1000:03}'
def mix():
    performance.depths()
    p=performance.track('v3',starts)
    np.savetxt('v3/track.txt',p,fmt='%.7f')
    t=np.arange(30*S)/S
    master=np.zeros((len(t),2))
    def add(start,x,pan=0):
        j=int(start*S);n=min(len(x),len(t)-j)
        master[j:j+n]+=x[:n,None]*np.sqrt([1-pan,1+pan])
    for k in range(2):
        master[:,k]+=.009*noise(len(t),660,9100)*(.84+.17*np.sin(t*1.6))+.005*noise(len(t),61,195)
    def note(at,f,volume,d,attack=.003,drop=0,pan=0):
        u=np.arange(int(S*d*6))/S
        add(at,volume*np.minimum(1,u/attack)*np.exp(-u/d)*np.sin(2*np.pi*(f*u+drop*(1-np.exp(-u*12)))),pan)
    for at,base in [(0,55),(5,51.91),(9,55),(12,73.42),(16,65.41),(20,61.74),(23,58.27),(27.2,46.25)]:
        for h,pan in [(1,-.3),(1.009,.38),(1.5,.22),(3.01,-.45)]:
            note(at,base*h,.045/h,3,1.4,0,pan)
    for at in (.58,.84,7.47):
        note(at,1450,.056,.26,.001,1,.44)
        note(at,2205,.044,.14,.001,.5,.29)
    for at in (7.06,11.7,20.9,27.32):
        note(at,44,.175,1.15,.01,6)
    for at in (24.04,24.53,27.24,27.39):
        for hz in (98,188,400,781):note(at,hz,.087,.121,.002,1,-.47)
        add(at,.095*noise(10000,180,4700)*np.exp(-np.arange(10000)/1200),-.51)
    for at in (.34,7.12,23.97):
        u=np.arange(18000)/S
        add(at,noise(len(u),76,880)*np.exp(-u*19)*.055,.3)
    subs=[]
    for i,(_,woman,words) in enumerate(json.load(open('key.json'))):
        sr,x=wavfile.read(f'v3/{i}.wav')
        x=signal.resample_poly(x.astype(float)/32768,S,sr)
        x=filt(x,88 if woman else 68,7300)
        x=x*.142/np.std(x)
        # Breath component modulated by the voiced envelope.
        env=signal.sosfilt(signal.butter(1,26,fs=S,output='sos'),abs(x))
        x+=noise(len(x),1900,6650)*env*(.26 if i==6 else .077)
        x=.82*np.tanh(x*1.48)
        pan=-.125 if woman else .125
        for delay,vol in [(0,1),(.029,.082),(.057,.064),(.097,.032)]:
            add(starts[i]+delay,x*vol,pan if not delay else -.35)
        tail=noise(22600,440,3050)*np.exp(-np.arange(22600)/4120)
        add(starts[i]+.041,signal.fftconvolve(x,tail)*.0021,-pan)
        end=min(starts[i]+len(x)/S+.11,starts[i+1]-.17 if i<6 else 27.17)
        words=words.replace(' la llave de',' la llave\nde').replace(' lleva diez',' lleva\ndiez').replace(' explícame esta',' explícame\nesta').replace(' lo instalé','\nlo instalé').replace(' está detrás',' está\ndetrás')
        subs.append(f'{i+1}\n{tc(starts[i])} --> {tc(end)}\n{words}\n')
    Path('v3/dialogue.srt').write_text('\n'.join(subs))
    master*=np.minimum(1,np.minimum(t*8,(30-t)*2))[:,None]
    wavfile.write('v3/mix.wav',S,(np.tanh(master*1.32)*31500).astype('int16'))
if __name__=='__main__':mix()
