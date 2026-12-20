// Escena C / P06–P07 — Primer asentamiento estacional junto al río, crepúsculo civil. Unidades: metros.
// Física: dos fuentes de luz con temperaturas de color distintas — cielo crepuscular (~10 000 K, azul,
// difusa) y hoguera (~1 800 K, naranja, puntual, ley del inverso del cuadrado, parpadeo por turbulencia).
// Figuras humanas con proporciones antropométricas medias (estatura 1,55–1,80 m; cabeza ≈ 1/7,5 de la altura),
// marcha con péndulo de piernas (cadencia ≈ 1,8 pasos/s). Refugios cónicos de postes y ramaje.
// Las figuras se ven en contraluz/semisilueta: decisión de dirección que evita el «valle inquietante» con un
// trazador SDF, y coherente con la luz física de la escena.
const vec3 SUNDIR = normalize(vec3(-0.6,0.035,-0.8));


float sdCapsule(vec3 p, vec3 a, vec3 b, float r){ vec3 pa=p-a, ba=b-a; float h=saturate(dot(pa,ba)/dot(ba,ba)); return length(pa-ba*h)-r; }
float sdCone(vec3 p, float h, float r){ vec2 q=vec2(length(p.xz),p.y); vec2 k=normalize(vec2(h,r));
  return max(q.x*k.x+(q.y-h)*k.y, -q.y); }
float smin(float a,float b,float k){ float h=saturate(0.5+0.5*(b-a)/k); return mix(b,a,h)-k*h*(1.0-h); }

float human(vec3 p, float H, float phase, float walk, float crouch){
  float s=H/1.75; p/=s;
  float sw=sin(phase)*0.35*walk; float bob=abs(cos(phase))*0.03*walk;
  p.y-=bob; vec3 hip=vec3(0.0,0.92-crouch*0.35,0.0);
  float d=sdCapsule(p,hip,vec3(0.0,1.42-crouch*0.30,0.03*crouch),0.13);                      // torso
  d=smin(d,length(p-vec3(0.0,1.62-crouch*0.32,0.05+crouch*0.15))-0.105,0.05);                   // cabeza
  vec3 kneeL=hip+vec3(-0.09,-0.44,0.44*sin(sw)+crouch*0.35), kneeR=hip+vec3(0.09,-0.44,-0.44*sin(sw)+crouch*0.35);
  d=smin(d,sdCapsule(p,hip+vec3(-0.09,0,0),kneeL,0.075),0.04); d=smin(d,sdCapsule(p,hip+vec3(0.09,0,0),kneeR,0.075),0.04);
  d=min(d,sdCapsule(p,kneeL,vec3(-0.09,0.05,kneeL.z-0.1*walk*max(sin(phase),0.0)-crouch*0.2),0.06));
  d=min(d,sdCapsule(p,kneeR,vec3(0.09,0.05,kneeR.z-0.1*walk*max(-sin(phase),0.0)-crouch*0.2),0.06));
  vec3 sh=vec3(0.0,1.40-crouch*0.30,0.02);
  d=min(d,sdCapsule(p,sh+vec3(-0.19,0,0),sh+vec3(-0.24,-0.58,-0.30*sin(sw)+crouch*0.35),0.05));
  d=min(d,sdCapsule(p,sh+vec3(0.19,0,0),sh+vec3(0.24,-0.58,0.30*sin(sw)+crouch*0.35),0.05));
  // túnica de piel/fibra (tronco cónico hombros->rodillas) y cabello
  vec3 tp=p-vec3(0.0,0.62-crouch*0.25,0.02); float tun=max(length(tp.xz*vec2(1.0,1.25))-mix(0.23,0.15,saturate(tp.y/0.8)), abs(tp.y-0.4)-0.4);
  d=smin(d,tun,0.04);
  d=smin(d,length((p-vec3(0.0,1.66-crouch*0.32,0.0+crouch*0.15))*vec3(1.0,0.8,1.0))-0.11,0.03);
  return d*s; }
float hut(vec3 p, float h, float r){ float c=sdCone(p,h,r);
  float a=atan(p.z,p.x); float poles=abs(fract(a*7.0/PI)-0.5)*0.05;                         // irregularidad del ramaje
  c=c-poles-vnoise3(p*9.0)*0.05-vnoise3(p*31.0)*0.015;
  for(int i=0;i<6;i++){ float a=float(i)*1.047+0.3; vec3 tip=vec3(cos(a)*0.25,h+0.55,sin(a)*0.25);  // postes que asoman
    c=min(c,sdCapsule(p,vec3(cos(a)*r*0.95,0.0,sin(a)*r*0.95),tip,0.035)); }
  return c; }
float groundH(vec2 p){ return fbm2(p*0.08,4)*0.9-0.4; }
#define FIRE vec3(0.0,groundH(vec2(0.0))+0.32,0.0)

vec2 map(vec3 p){
  vec2 r=vec2(p.y-groundH(p.xz),0.0);
  vec2 hp=p.xz; float hd=hut(p-vec3(-4.2,groundH(vec2(-4.2,-3.0)),-3.0),3.0,2.1); if(hd<r.x) r=vec2(hd,1.0);
  hd=hut(p-vec3(3.6,groundH(vec2(3.6,-6.5)),-6.5),3.4,2.4); if(hd<r.x) r=vec2(hd,1.0);
  hd=hut(p-vec3(-1.0,groundH(vec2(-1.0,-11.0)),-11.0),2.8,2.0); if(hd<r.x) r=vec2(hd,1.0);
  // hoguera: anillo de piedras + leña
  float st=1e9; for(int i=0;i<9;i++){ float a=float(i)*2.0*PI/9.0; st=min(st,length((p-FIRE-vec3(cos(a)*0.55,-0.32,sin(a)*0.55))*vec3(1.0,1.5,1.0))-0.14); }
  if(st<r.x) r=vec2(st,2.0);
  float lg=min(sdCapsule(p,FIRE+vec3(-0.35,-0.3,-0.1),FIRE+vec3(0.1,0.05,0.05),0.05),sdCapsule(p,FIRE+vec3(0.35,-0.3,0.1),FIRE+vec3(-0.05,0.05,0.0),0.05));
  if(lg<r.x) r=vec2(lg,3.0);
  // personas: 2 agachadas junto al fuego, 1 de pie, 2 caminando hacia el campamento con una carga
  float t=uTime;
  float h1=human((p-vec3(-0.95,groundH(vec2(-0.95,1.05))-0.02,1.05))*vec3(1,1,-1),1.62,0.0,0.0,1.0); if(h1<r.x) r=vec2(h1,4.0);
  float h2=human((p-vec3(1.15,groundH(vec2(1.15,0.2)),0.2))*vec3(-1,1,1),1.70,0.0,0.0,0.9); if(h2<r.x) r=vec2(h2,4.0);
  float h3=human((p-vec3(0.55,groundH(vec2(0.55,2.3)),2.3))*vec3(1,1,-1),1.78,0.0,0.0,0.0); if(h3<r.x) r=vec2(h3,4.0);
  float wz=-9.5+t*1.25; vec3 q=p-vec3(-2.1,groundH(vec2(-2.1,wz)),wz);
  float h4=human(q,1.68,t*1.8*PI,1.0,0.0); if(h4<r.x) r=vec2(h4,4.0);
  float wz2=-11.0+t*1.18; vec3 q2=p-vec3(-2.9,groundH(vec2(-2.9,wz2)),wz2);
  float h5=human(q2,1.58,t*1.8*PI+1.3,1.0,0.0); if(h5<r.x) r=vec2(h5,4.0);
  return r; }

vec3 nrm(vec3 p){ vec2 e=vec2(0.002,-0.002); return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x); }
float shadowTo(vec3 p, vec3 L, float maxt){ float r=1.0,t=0.05; for(int i=0;i<40;i++){ float h=map(p+L*t).x; r=min(r,12.0*h/t); t+=clamp(h,0.03,0.6); if(r<0.0||t>maxt) break; } return saturate(r); }
float ao(vec3 p, vec3 n){ float o=0.0; for(int i=1;i<=5;i++){ float h=0.12*float(i); o+=(h-map(p+n*h).x)/float(i); } return saturate(1.0-o*1.6); }

void main(){
  vec3 ro; vec3 rd=camRay(uv,ro);
  float flick=0.82+0.12*vnoise2(vec2(uTime*9.0,0.0))+0.06*vnoise2(vec2(uTime*23.0,4.0));
  vec3 fireCol=vec3(1.0,0.42,0.12)*38.0*flick;                       // ~1800 K
  vec3 sky=skyColor(rd,SUNDIR)*0.22+vec3(0.004,0.006,0.014);
  sky+=vec3(1.0,0.40,0.15)*pow(saturate(dot(rd,SUNDIR)),5.0)*0.25*saturate(1.0-rd.y*4.0);
  float t=0.05; float m=-1.0;
  for(int i=0;i<160;i++){ vec2 h=map(ro+rd*t); if(abs(h.x)<0.0008*t){ m=h.y; break; } t+=h.x*0.8; if(t>60.0){ m=-1.0; break; } }
  vec3 col=sky; float depth=1e4;
  if(m>=0.0){
    vec3 p=ro+rd*t; vec3 n=nrm(p); depth=camDepth(p); vec3 v=-rd;
    vec3 alb; float rough=0.9;
    if(m<0.5){ alb=mix(vec3(0.045,0.04,0.028),vec3(0.03,0.045,0.018),saturate(fbm2(p.xz*0.5,3)*1.5-0.3)); }
    else if(m<1.5){ alb=vec3(0.22,0.17,0.10)*(0.6+0.8*vnoise3(p*vec3(3,25,3))); }
    else if(m<2.5){ alb=vec3(0.18,0.17,0.16); rough=0.7; }
    else if(m<3.5){ alb=vec3(0.05,0.03,0.02); }
    else { alb=vec3(0.085,0.055,0.04); rough=0.6; }            // piel/vestimenta de fibra y cuero (rango de albedo realista)
    vec3 L=FIRE+vec3(0,0.3,0)-p; float dl=length(L); L/=dl;
    float fs=shadowTo(p+n*0.02,L,dl-0.3); float o=ao(p,n);
    col=brdf(n,v,L,alb,rough,0.0)*fireCol*fs/(dl*dl+0.3);
    col+=alb*(vec3(0.020,0.030,0.060)*(0.5+0.5*n.y))*o;                       // cúpula del cielo crepuscular
    col+=brdf(n,v,SUNDIR,alb,rough,0.0)*vec3(1.0,0.40,0.15)*0.10*shadowTo(p+n*0.03,SUNDIR,40.0);
    if(m>2.5 && m<3.5) col+=vec3(1.0,0.3,0.05)*2.0*saturate(1.0-length(p-FIRE)/0.6);  // brasas
    float fogd=1.0-exp(-t*0.045); col=mix(col,sky*0.6,fogd);
  }
  // llamas: volumen emisivo procedural (temperatura decreciente con la altura -> color)
  { float acc=0.0; vec3 fc=vec3(0.0);
    for(int i=0;i<24;i++){ float ts=0.0+float(i)*0.05; vec3 c0=FIRE+vec3(0,0.35,0)-ro; float tc=dot(c0,rd); float s=tc-0.6+ts;
      if(s<0.0||s>t) continue; vec3 q=ro+rd*s-FIRE; float hgt=q.y+0.25;
      float rad=0.32*(1.0-saturate(hgt/1.1)); float turb=fbm3(vec3(q.x*4.0,q.y*3.0-uTime*4.0,q.z*4.0),4);
      float d=saturate((rad-length(q.xz)+turb*0.25-0.12)*6.0)*saturate(1.0-hgt/1.2)*step(0.0,hgt);
      float T=1.0-saturate(hgt/1.0); fc+=d*mix(vec3(0.9,0.15,0.02),vec3(1.0,0.75,0.35),T)*0.05*30.0*flick; }
    col+=fc; }
  frag=vec4(col,depth);
}
