"""Direct the two MBROLA speakers from a timed Spanish diphone score."""
import json,subprocess
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

# Each word has a duration in ms and an endpoint in Hz. Capitals mark stress.
LINES=[
'lEo:392:207 _:275:179 kiEn:290:244 te:140:214 diO:265:220 la:125:198 YAbe:376:183 de:130:172 mi:153:184 kAsa:472:149',
'tu:172:113 mamA:425:97 _:417:102 aiEr:339:130 por:204:112 la:124:110 tArde:462:86',
'lEo:382:164 _:388:165 mi:159:192 mamA:362:209 YEba:280:188 diEs:332:225 Anios:407:174 _:94:171 muErta:526:143',
'entOnses:756:105 _:245:112 eksplIkame:825:143 Esta:326:114 fOto:488:88',
'Ese:325:193 espEjo:606:151 _:384:158 lo:167:178 instalE:510:210 Esta:304:180 maniAna:628:143',
'inEs:455:123 _:348:100 kiEn:333:146 estA:348:131 detrAs:492:109 de:158:105 tI:302:129',
'nO:263:167 _:106:152 Abras:549:134']
BASE={'_':1,'l':64,'r':43,'s':89,'j':94,'Y':75,'p':69,'t':62,'b':51,'d':54,'i':77,'u':75,'m':78,'n':67}
def compile_line(i,female):
    events=[];ms=0
    prev=183 if female else 105
    for item in LINES[i].split():
        word,dur,f0=item.split(':')
        dur,f0=int(dur),int(f0)
        stress=np.array([a in 'AEIOU' for a in word])
        phones=[a.lower() if a!='Y' else a for a in word]
        weights=np.array([BASE.get(a,87) for a in phones])*np.where(stress,1.49,1.)
        edges=np.rint(np.r_[0,weights.cumsum()]*dur/sum(weights)).astype(int)
        for k,p in enumerate(phones):
            pitch=prev+(f0-prev)*(k+.54)/len(word)+stress[k]*(16 if female else 11)
            if p=='i' and k and word[k-1]=='n':pitch-=10
            events.append([ms,p,int(round(pitch))])
            ms+=int(edges[k+1]-edges[k])
        prev=f0
    events+=[[ms,'_',prev],[ms+195,'_',prev]]
    pho=[];marks=[]
    for (a,p,h),(b,_,_) in zip(events,events[1:]):
        marks.append([a/1000,{'j':'x','Y':'J^','r':'*'}.get(p,p)])
        pho.append(f'{p} {b-a} 50 {h}')
    db='es3' if female else 'mx1'
    out=Path(f'v3/{i}')
    out.with_suffix('.pho').write_text('\n'.join(pho)+'\n')
    subprocess.run(['./mbrola',db,str(out)+'.pho',str(out)+'.wav'],check=True)
    sr,a=wavfile.read(str(out)+'.wav')
    marks.append([len(a)/sr,'_'])
    out.with_suffix('.json').write_text(json.dumps(marks))
    print(i,db,ms,len(a)/sr,a.max())
if __name__=='__main__':
    for i,(_,female,_) in enumerate(json.load(open("key.json"))):
        compile_line(i,female)
