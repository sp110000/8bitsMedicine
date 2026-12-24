// BySP V11 CPU performance renderer. RGB24 textures, calibrated depth in pixels.
// Camera stays fixed. Screen coordinates are in the original 470 x 836 plate.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <string>
using namespace std;
constexpr int W=470,H=836,N=W*H;
using byte3=unsigned char[3];
struct Plate {byte3 rgb[N];float depth[N];};
Plate tex[6];
struct Eye {float x,y,w,h,slope;};
struct Rig {float l,r,mid,slope,bow,gap,scale,cx,cy;Eye eyes[2];};
const Rig rigs[]={
 {300,419,503,-.37,3,13,1,278,332,{{211,324,46,18,-.27},{366,274,34,17,-.35}}},
 {178,303,459,.025,0,1,1,241,300,{{167,289,43,10,.03},{318,293,40,10,.06}}},
 {139,302,500,.17,5,20,1.27,232,307,{{161,262,49,21,.2},{352,301,49,22,.17}}},
 {},{176,243,525,-.04,0,10,.55,208,420,{{163,425,24,7,-.05},{256,420,24,7,-.04}}},{}};
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float bell(float x){return expf(-x*x);}
float smooth(float x){x=sat(x);return x*x*(3-2*x);}
#ifdef BYSP_V3
#include "v3/expression.hpp"
#endif
struct Track {float id,jaw,round,wide,yaw,pitch,roll,brow,blink;};
struct V {float x,y,z,u,v,lit;};
struct Frame {
 byte3 out[N];float zbuf[N];
 int id; Track a;float t;
 void tri(V p,V q,V r,bool oral=false){
  float ax=q.x-p.x,ay=q.y-p.y,bx=r.x-p.x,by=r.y-p.y,det=ax*by-bx*ay;
  if(fabsf(det)<.0001)return;
  int x0=max(0,(int)ceilf(min({p.x,q.x,r.x}))),x1=min(W-1,(int)max({p.x,q.x,r.x}));
  int y0=max(0,(int)ceilf(min({p.y,q.y,r.y}))),y1=min(H-1,(int)max({p.y,q.y,r.y}));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
   float b=((x-p.x)*by-(y-p.y)*bx)/det,c=(ax*(y-p.y)-ay*(x-p.x))/det,d=1-b-c;
   if(min({b,c,d})<-.0001f)continue;
   float z=p.z*d+q.z*b+r.z*c;int k=y*W+x;
   if(z<zbuf[k])continue;
   zbuf[k]=z;
   float u=p.u*d+q.u*b+r.u*c,v=p.v*d+q.v*b+r.v*c,L=p.lit*d+q.lit*b+r.lit*c;
   if(oral){
    // Recessed arcade with separate incisor, cavity and tongue shading.
    float h=sat(1-u*u),ridge=fabsf(remainderf((u-(id==0?.18f:0))*3.7f,.99f));
    float edge=.014f+.079f*powf(1-2*ridge,5)+.099f*u*u+.024f*cosf(9*u);
    float teeth=smooth((.36f+.26f*a.wide-.22f*a.round-edge-v)*10)*smooth((h-.24f)*4);
    float tone=(id==4?112:86)*teeth*h*(1-.23f*bell(ridge/.07f))*(.87f+.2f*u)*smooth(.2f+v*6);
    float tongue=19*h*bell((v-.84f)/.21f);
    #ifdef BYSP_V3
    tone*=.95f-.35f*a.round+.04f*sinf(58*u);
    tone+=17*h*bell((v-.86f)/.09f)*a.wide;
    tongue+=18*h*bell((v-.74f)/.17f)*a.jaw*(1-a.round);
    #endif
    out[k][0]=12+tone+tongue;out[k][1]=4+tone*.86f+tongue*.37f;out[k][2]=4+tone*.73f+tongue*.32f;
   }else{
    u=clamp(u,0.f,W-1.001f);v=clamp(v,0.f,H-1.001f);
    int j=int(u)+W*int(v);u-=int(u);v-=int(v);auto &m=tex[id].rgb;
    for(int i=0;i<3;i++){
     float A=m[j][i]+u*(m[j+1][i]-m[j][i]),B=m[j+W][i]+u*(m[j+W+1][i]-m[j+W][i]);
     out[k][i]=clamp(L*(A+v*(B-A)),0.f,255.f);
    }
   }
  }
 }
 void quad(V p,V q,V r,V s,bool oral=false){tri(p,q,s,oral);tri(p,s,r,oral);}
 void render(Track row,int f){
  a=row;t=(f+.5f)/24;id=int(row.id);const Rig &g=rigs[id];
  #ifdef BYSP_V3
  Expression e3(t);
  a.jaw=clamp(a.jaw*(.86f+.06f*e3.threat),0.f,1.f);
  #endif
  fill(zbuf,zbuf+N,-10000.f);memcpy(out,tex[id].rgb,sizeof out);
  float Y=a.yaw*.017453f,P=a.pitch*.017453f,R=a.roll*.017453f;
  float cy=cosf(Y),sy=sinf(Y),cp=cosf(P),sp=sinf(P),cr=cosf(R),sr=sinf(R);
  V last[2][212],col[2][212];
  for(int i=0;i<=235;i++){
   float x=i*2.f,h=(g.r-g.l)*.5f,dx=x-(g.l+h),u=clamp(dx/max(1.f,h),-1.f,1.f);
   float w=1-u*u,mid=g.mid+g.slope*u*h+g.bow*u*u;
   float gape=g.scale*(31*a.jaw+3*a.wide)*w*(1-.37f*a.round*u*u);
   for(int side=0;side<2;side++){
    float seam=mid+g.gap*w*(side-.5f);
    if(id==3||id==5)seam=418;
    for(int j=0;j<=210;j++){
     float y=seam+((side?836:0)-seam)*j/210.f;
     float X=x,Z=0,B=y,L=1;
     if(id==3||id==5){
      // Phone held at an angle, then the door swings about its right hinge.
      float ang=id==3?.05f*sinf(5*t)+.055f: .25f*smooth((t-27.25f)*2);
      float hinge=id==3?235:470;
      Z=(x-hinge)*sinf(ang);X=hinge+(x-hinge)*cosf(ang);
      B+=id==3?4*sinf(7*t):0;
      if(id==5){
       L=.95f+.6f*smooth((t-27.25f)*2);
       float dx=x-321,dy=y-327;
       float grip=.46f*smooth((t-27.21f)*3)*smooth((147-hypotf(dx,dy))/53);
       X+=dx*(cosf(grip)-1)-dy*sinf(grip);
       B+=dy*(cosf(grip)-1)+dx*sinf(grip);
      }
     }else{
      Z=tex[id].depth[min(835,int(y))*W+min(469,int(x))];
      float s=g.scale,dy=(y-seam)/s;
      float local=bell(dx/(h*1.14f))*bell(dy/51);
      float open=gape-g.gap*w;
      // Jaw rotation about the temporomandibular pivot plus lip protrusion.
      float jaw=side?smooth(dy/45)*bell(dx/(h*2.05f))*bell(dy/132):0;
      B+=(side?.77f:-.23f)*open*bell(dy/67)+jaw*(1-w)*s*a.jaw*10;
      Z+=s*(12*a.round*local-7*jaw*a.jaw);
      X+=dx*(.18f*a.wide-.39f*a.round)*local+(id==0?1:0)*(9*a.round*local-6*jaw*a.jaw);
      B-=s*3*a.wide*local*u*u;
      #ifdef BYSP_V3
      float corner=bell((fabsf(dx)/h-.91f)/.36f)*bell(dy/(29*s));
      float cheek=bell((fabsf(dx)/h-1.19f)/.52f)*bell((dy+55*s)/(47*s));
      B+=s*(corner*(5.7f*e3.loss+2.4f*e3.threat-2.9f*u*e3.doubt)
            -cheek*(5*e3.tension+2*a.wide));
      X+=s*(corner*u*(2.6f*e3.tension-2.2f*e3.loss)+cheek*u*(3*e3.tension));
      Z+=s*(cheek*5*e3.tension+3*local*e3.loss);
      L+=.044f*cheek*e3.tension;
      if(id==4)L+=.087f*bell((y-482)/115)*e3.threat;
      #endif
      for(auto e:g.eyes){
       float ex=(x-e.x)/e.w,ey=(y-e.y-(x-e.x)*e.slope)/e.h;
       float lid=bell(ex*.95f)*bell(ey*.58f);
       B-=s*9*a.brow*bell(ex*.82f)*bell((ey+2.35f)*.73f);
       B+=a.blink*e.h*(.38f-clamp(ey,-1.3f,1.3f))*smooth((1.33f-fabsf(ex))/.52f)*smooth((2.6f-fabsf(ey))/1.32f);
       #ifdef BYSP_V3
       float sign=e.x<g.cx?1:-1;
       float brow=bell(ex*.86f)*bell((ey+2.44f)*.85f);
       float inner=bell((ex-sign*.66f)*1.2f)*bell((ey+2.2f)*.74f);
       float iris=bell(ex*1.48f)*bell(ey*.88f)*(1-a.blink);
       X+=s*(iris*e3.lookX+inner*sign*3.4f*e3.doubt);
       B+=s*(iris*e3.lookY-8*inner*e3.loss-brow*(5*e3.threat+4*sign*e3.doubt)
               +ey*lid*(4*e3.threat-3*e3.tension)*(1-a.blink));
       #else
       X+=s*lid*(2.2f*tanhf(5*sinf(t*3.3f))+.34f*a.yaw);
       #endif
       Z+=s*lid*a.blink*2;
       L-=.4f*a.blink*bell(ey*.9f)*bell(ex);
       B-=s*3.5f*a.brow*lid;
      }
      float head=smooth((y+20)/100)*smooth((g.mid+190*s-y)/(100*s));
      if(id==4)head*=smooth((570-y)/50)*smooth((350-x)/75);
      if(id==1)head*=smooth((587-y)/60);
      // Neck swivel and clavicle motion, with a recoil on the latch sound.
      float lean=1.8f*a.roll+3*sinf(t*2.1f);
      float recoil=bell((t-24.12f)/.19f)+bell((t-25.58f)/.22f);
      X+=head*(lean-8*recoil);
      B+=head*(.8f*a.pitch-6*recoil);
      Z+=head*(8*sinf(t*2.8f)-26*recoil);
      float A=X-g.cx,D=B-g.cy,E=Z-35*s;
      float rx=cy*A+sy*E,rz=cy*E-sy*A;
      float ry=cp*D+sp*rz;rz=cp*rz-sp*D;
      X+=head*(cr*rx-sr*ry-A);B+=head*(sr*rx+cr*ry-D);
      Z+=head*(rz-E);
      L+=head*(.045f*a.yaw*(x-g.cx)/480+.014f*sinf(t*4));
      float breath=sinf(t*3.2f)*s;
      B+=breath*(2+smooth((y-g.mid)/90)*3);
      if(id==1&&y>550){float hand=smooth((y-550)/100)*bell((x-248)/122);
       float lift=smooth((t-4.1f)/.72f)-smooth((t-6.65f)/.81f);
       B+=hand*(39-56*lift+7*sinf(t*4));X+=hand*(19*lift-9+6*cosf(t*2));}
     }
     float ref=tex[id].depth[min(835,int(y))*W+min(469,int(x))];
     float persp=1400/(1400+ref-Z);
     X=235+(X-235)*persp;B=418+(B-418)*persp;
     col[side][j]={X,B,Z,x,y,L};
     if(i&&j)quad(last[side][j-1],col[side][j-1],last[side][j],col[side][j]);
    }
   }
   if(i&&x>=g.l&&x<=g.r+2){
    auto oral=[](V v,float k,float b){v.u=k;v.v=b;v.z-=.4f;return v;};
    float prev=u-2/h;
    quad(oral(last[0][0],prev,0),oral(col[0][0],u,0),oral(last[1][0],prev,1),oral(col[1][0],u,1),true);
   }
   memcpy(last,col,sizeof last);
  }
 }
};
int main(int argc,char**argv){
 vector<Track> rows(720);
 #ifdef BYSP_V3
 ifstream file("v3/track.txt");
 #else
 ifstream file("take/track.txt");
 #endif
 for(auto &a:rows)if(!(file>>a.id>>a.jaw>>a.round>>a.wide>>a.yaw>>a.pitch>>a.roll>>a.brow>>a.blink)||!(a.id>=0&&a.id<=5))return 2;
 for(int i=0;i<6;i++){
  if(!ifstream(to_string(i)+".rgb",ios::binary).read((char*)tex[i].rgb,N*3))return 3;
  if(i!=3&&i!=5&&!ifstream(to_string(i)+".depth",ios::binary).read((char*)tex[i].depth,N*4))return 4;
 }
 int end=argc>1?argc-1:720;
 #pragma omp parallel for ordered schedule(dynamic,1) num_threads(5)
 for(int i=0;i<end;i++){
  int f=argc>1?atoi(argv[i+1]):i;
  if(f<0||f>=720)abort();
  Frame frame;frame.render(rows[f],f);
  #pragma omp ordered
  fwrite(frame.out,1,N*3,stdout);
 }
}
