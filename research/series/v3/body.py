"""MakeHuman HM08 rest geometry and skeleton, in model units, Y up."""
import numpy as np
from collections import defaultdict

def read_mesh(path):
    points,groups=[],defaultdict(list)
    for l in open(path):
        fields=l.split()
        if l.startswith('v '): points.append(list(map(float,fields[1:])))
        if l.startswith('g '): g=fields[1]
        if l.startswith('f '): groups[g].append([int(a.split('/')[0])-1 for a in fields[1:]])
    pos=np.array(points)
    joints={g[6:]:pos[np.unique(f)].mean(0) for g,f in groups.items() if g.startswith('joint-')}
    return pos,groups,joints

from scipy.spatial.transform import Rotation
from scipy import sparse

def unit(v):
    return v/max(np.linalg.norm(v),1e-9)

def aim(u,v):
    a,b=unit(u),unit(v)
    return Rotation.from_quat(np.r_[np.cross(a,b),1+a@b]).as_matrix()

def rot(x=0,y=0,z=0):
    return Rotation.from_euler('xyz',[x,y,z],degrees=True).as_matrix()

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def ik(a,b,c,target,pole):
    l,m=np.linalg.norm(b-a),np.linalg.norm(c-b)
    d=np.clip(np.linalg.norm(target-a),abs(l-m)+.001,l+m-.001)
    u=unit(target-a)
    v=unit(pole-u*(u@pole))
    h=(l*l+d*d-m*m)/(2*d)
    return a+h*u+np.sqrt(max(0,l*l-h*h))*v,a+d*u

class Skeleton:
    def __init__(self,path):
        p,groups,j=read_mesh(path)
        self.j=j
        ids,faces=np.unique(np.array(groups['body']),return_inverse=True)
        self.p=p[ids]
        self.faces=faces.reshape(-1,4)
        self.bones={}
        def chain(parent,names):
            for a,b in zip(names,names[1:]):
                self.bones[a]=parent,b
                parent=a
        chain(None,['pelvis','spine-4','spine-3','spine-2','spine-1','neck','head','head-2'])
        self.bones['mouth']='head','jaw'
        for s in ['l-','r-']:
            chain('spine-1',[s+k for k in ('clavicle','shoulder','elbow','hand','hand-2')])
            chain('pelvis',[s+k for k in ('upper-leg','knee','ankle','foot-1','foot-2')])
            for k in range(1,6):
                for part,parent in [('finger','hand'),('toe','ankle')]:
                    names=[s+part+f'-{k}-{i}' for i in range(1,5)]
                    chain(s+parent,[n for n in names if n in j])
        D=[]
        for a,(_,b) in self.bones.items():
            u=j[b]-j[a]
            diff=self.p-j[a]
            v=diff-np.clip(diff@u/(u@u),0,1)[:,None]*u
            D.append((v*v).sum(1))
        D=np.stack(D,1)
        weights=np.exp(-(D-D.min(1,keepdims=True))/.023)
        weights/=weights.sum(1,keepdims=True)
        i=self.faces.flatten()
        k=np.roll(self.faces,1,axis=1).flatten()
        A=sparse.coo_matrix((np.ones(len(i)),(i,k)),shape=(len(self.p),)*2).tocsr()
        A=A+A.T+sparse.eye(len(self.p))*6
        for _ in range(6): weights=A@weights/A.sum(axis=1).A
        weights[weights<.002]=0
        self.weights=weights/weights.sum(axis=1,keepdims=True)
        self.joint_ids=self.weights.argmax(1)
        self.labels=np.array(list(self.bones))[self.joint_ids]
        self.bind=np.einsum('ij,ik->ijk',self.weights,np.c_[self.p,np.ones(len(self.p))]).reshape(len(self.p),-1)
        self.mat=sparse.csr_matrix(self.bind)
        del self.bind
    def pose(self,t,woman):
        j=self.j
        u=smooth
        breath=np.sin(3.4*t)
        start=u((t-.04)/.88)
        step=u((t-6.98)/.76)
        recoil=u((t-23.98)/.48)
        weight=step if woman else start
        lean=(.16-.38*step-.22*recoil) if woman else -.13+.26*start-.18*recoil
        shift=np.array([.16*np.sin(weight*np.pi),-.145-.115*np.sin(weight*np.pi),lean])
        world={}
        def put(a,R,q):
            world[a]=(R,q)
        def pos(a,parent):
            R,Q=world[parent]
            return Q+R@(j[a]-j[parent])
        put('pelvis',np.eye(3),j['pelvis']+shift)
        bend=(2-6*step-5*recoil if woman else -1+4*start)+breath*.44
        for n,(a,parent) in enumerate([('spine-4','pelvis'),('spine-3','spine-4'),('spine-2','spine-3'),('spine-1','spine-2'),('neck','spine-1'),('head','neck')]):
            pitch=bend*min(1,(n+1)/4)
            yaw=0
            if n>=4:
                pitch+=(-6+8*start-9*step if woman else 5-4*start+7*step)+1.4*np.sin(5*t)
                yaw=(24 if woman else -25)*recoil
            put(a,rot(pitch,yaw,.8*breath),pos(a,parent))
        put('mouth',world['head'][0],pos('mouth','head'))
        for n,s in enumerate(('l-','r-')):
            side=1-2*n
            def chain2(a,b,c,parent,target,pole,endrot):
                a,b,c=[s+x for x in (a,b,c)]
                root=pos(a,parent)
                mid,end=ik(j[a],j[b],j[c],target-root+j[a],np.array(pole))
                put(a,aim(j[b]-j[a],mid-j[a]),root)
                put(b,aim(j[c]-j[b],end-mid),root+mid-j[a])
                put(c,endrot,root+end-j[a])
            stride=step if woman else start
            foot=np.array([1.14*side,j[s+'ankle'][1],.72*side])
            if n==0:
                foot[1]+=.39*np.sin(stride*np.pi)
                foot[2]+=(-1.15 if woman else .93)*stride
            chain2('upper-leg','knee','ankle','pelvis',foot,[.12*side,0,1],rot(y=side*5))
            put(s+'clavicle',world['spine-1'][0],pos(s+'clavicle','spine-1'))
            raise_hand=(start*(1-.95*u((t-6.86)/.84)) if not woman else .8*step)
            if t>15: raise_hand=(.45+.55*recoil) if woman else .35-.18*recoil
            active=(n==0 if woman else n==1)
            lift=raise_hand if active else .04+.06*breath
            shoulder=pos(s+'shoulder',s+'clavicle')
            target=shoulder+np.array([side*(.36-1.36*lift),-4.35+4.58*lift, .56+2.64*lift+.11*breath])
            chain2('shoulder','elbow','hand',s+'clavicle',target,[.43*side,-1,-.38],
                   aim(j[s+'finger-3-1']-j[s+'hand'],np.array([-.15*side,-1+1.54*lift,.36+.42*lift])))
            for a,(parent,b) in self.bones.items():
                if not a.startswith(s) or a in world:continue
                curl=9+lift*13 if 'finger' in a else 0
                put(a,world[parent][0]@rot(curl,0,0),pos(a,parent))
        transforms=np.stack([np.vstack((world[a][0].T,world[a][1]-world[a][0]@j[a])) for a in self.bones])
        return self.mat@transforms.reshape(-1,3),world

def garment(skel,woman):
    v=skel.p.copy()
    x,y,z=v.T
    indices=skel.faces
    normals=np.zeros_like(v)
    a,b,c,d=v[indices].transpose(1,0,2)
    for col in indices.T:np.add.at(normals,col,np.cross(c-a,d-b))
    normals/=np.maximum(1e-8,np.linalg.norm(normals,axis=1)[:,None])
    arm=np.array([any(w in n for w in ('elbow','shoulder','hand','finger')) for n in skel.labels])
    hair=(y>7.95-.62*np.clip(1.35-z,0,2)-.45*np.abs(x))
    skin=((y>5.63)&~hair)|(arm&(np.abs(x)>4.22)&(y<2.7))
    shoes=(y<-6.75)
    mat=np.select([hair,skin,shoes,arm|(y>(.16 if woman else -.27))],[3,2,4,1],default=0)
    thickness=np.choose(mat,[.14,.16 if woman else .27,0,.18 if woman else .055,.12])
    thickness*=(.90+.095*np.cos(14*y+3*z)+.052*np.cos(28*y-5*x))
    v+=normals*thickness[:,None]
    if woman:
        mask=hair&(z<.66)
        v[mask,1]-=np.clip((7.99-y[mask])*.62,0,1.3)
    else:
        v[:,0]*=1+.10*smooth((y-1)/3)*smooth((7-y)/1.7)
    v[:,1]=np.maximum(v[:,1],-8.19)
    skel.mat=sparse.csr_matrix(np.einsum('ij,ik->ijk',skel.weights,np.c_[v,np.ones(len(v))]).reshape(len(v),-1))
    return mat[indices[:,0]]

FRAMES=list(range(0,34))+list(range(164,195))+list(range(574,609))
if __name__=='__main__':
    r=Skeleton('human.obj')
    np.save('v3/indices',r.faces)
    for w in (0,1):
        np.save('v3/material'+str(w),garment(r,w))
        for frame in FRAMES:
            v,world=r.pose(frame/24,w)
            scale=.95 if w else 1
            v=(v+[0,8.17,0])@rot(y=73 if w else -73).T*scale+[-5.55 if w else 5.55,0,0]
            anchors=np.stack([world[a][1] for a in ['head','neck','pelvis','r-finger-2-3','spine-1']])
            anchors=(anchors+[0,8.17,0])@rot(y=73 if w else -73).T*scale+[-5.55 if w else 5.55,0,0]
            np.save(f'v3/anchors{w}-{frame}',anchors)
            np.save(f'v3/body{w}-{frame}',v.astype('f'))
