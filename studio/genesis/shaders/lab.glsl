// Escena E / EP20–EP21 — Laboratorio autónomo (ciencia automatizada). Unidades: metros.
// Física/ingeniería representadas:
//  * Brazo robótico plano de 2 eslabones (L1 = 0,55 m, L2 = 0,45 m) sobre base giratoria. La pose se obtiene
//    por cinemática inversa analítica (ley del coseno): el efector sigue una trayectoria real entre el
//    estante de placas, el lector y el dispensador. Nada «flota»: cada articulación está unida a la anterior.
//  * Placas de 96 pocillos (formato SBS/ANSI: 127,76 × 85,48 mm, pocillos a 9 mm de paso), viales de vidrio.
//  * Iluminación de sala limpia: paneles de techo difusos (5 000 K) — luz de área aproximada.
const float L1=0.55, L2=0.45;
float sdBox(vec3 p, vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0); }
float sdRBox(vec3 p, vec3 b, float r){ return sdBox(p,b-r)-r; }
float sdCapsule(vec3 p, vec3 a, vec3 b, float r){ vec3 pa=p-a, ba=b-a; float h=saturate(dot(pa,ba)/dot(ba,ba)); return length(pa-ba*h)-r; }
float sdCylY(vec3 p, float r, float h){ vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h); return min(max(d.x,d.y),0.0)+length(max(d,0.0)); }

// trayectoria del efector: estante (A) -> lector (B) -> dispensador (C), con elevaciones; tiempo en s
vec3 target(float t){
  vec3 A=vec3(-0.62,0.93,0.15), B=vec3(0.05,0.98,0.72), C=vec3(0.62,0.95,0.12);
  float T=mod(t,9.0); vec3 lift=vec3(0.0,0.18,0.0);
  if(T<1.5) return mix(A+lift,A,smoothstep(0.0,1.0,T/1.5));
  if(T<3.0) return mix(A,A+lift,smoothstep(0.0,1.0,(T-1.5)/1.5));
  if(T<5.0) return mix(A+lift,B+lift,smoothstep(0.0,1.0,(T-3.0)/2.0));
  if(T<6.0) return mix(B+lift,B,smoothstep(0.0,1.0,(T-5.0)));
  if(T<7.5) return mix(B,C+lift,smoothstep(0.0,1.0,(T-6.0)/1.5));
  return mix(C+lift,A+lift,smoothstep(0.0,1.0,(T-7.5)/1.5)); }
vec2 gripPhase(float t){ float T=mod(t,9.0); return vec2(step(1.4,T)*step(T,6.05), T); }

const vec3 BASE=vec3(0.0,0.86,0.0);
void arm(float t, out vec3 sh, out vec3 el, out vec3 wr){
  vec3 tg=target(t); vec3 d=tg+vec3(0.0,0.16,0.0)-BASE-vec3(0,0.22,0);   // la pinza cuelga 0,16 m bajo la muñeca
  float yaw=atan(d.z,d.x); float rh=length(d.xz); float dist=clamp(length(vec2(rh,d.y)),0.15,L1+L2-1e-3);
  float c2=(dist*dist-L1*L1-L2*L2)/(2.0*L1*L2); float q2=-acos(clamp(c2,-1.0,1.0));              // codo arriba
  float q1=atan(d.y,rh)-atan(L2*sin(q2),L1+L2*cos(q2));
  vec3 dir=vec3(cos(yaw),0.0,sin(yaw));
  sh=BASE+vec3(0,0.22,0); el=sh+(dir*cos(q1)+vec3(0,sin(q1),0))*L1; wr=el+(dir*cos(q1+q2)+vec3(0,sin(q1+q2),0))*L2; }

vec2 map(vec3 p){
  vec2 r=vec2(p.y,0.0);                                                                   // suelo
  float bench=sdRBox(p-vec3(0.0,0.43,0.25),vec3(1.25,0.43,0.75),0.01); if(bench<r.x) r=vec2(bench,1.0);
  float back=sdBox(p-vec3(0.0,1.4,-0.62),vec3(1.6,1.4,0.03)); if(back<r.x) r=vec2(back,1.0);
  float side=min(sdBox(p-vec3(-1.6,1.4,0.6),vec3(0.03,1.4,1.3)),sdBox(p-vec3(1.6,1.4,0.6),vec3(0.03,1.4,1.3))); if(side<r.x) r=vec2(side,1.0);
  // instrumentos: lector de placas y dispensador (carcasas)
  float reader=sdRBox(p-vec3(0.05,0.98,0.88),vec3(0.26,0.12,0.18),0.02); if(reader<r.x) r=vec2(reader,2.0);
  float disp=sdRBox(p-vec3(0.68,1.08,0.0),vec3(0.18,0.22,0.2),0.02); if(disp<r.x) r=vec2(disp,2.0);
  // estante de placas con pila de placas de 96 pocillos
  for(int i=0;i<4;i++){ float pl=sdRBox(p-vec3(-0.62,0.885+float(i)*0.03-0.0,0.15+0.0),vec3(0.064,0.0072,0.043),0.002);
    vec3 w=p-vec3(-0.62,0.895+float(i)*0.03,0.15); vec2 g=w.xz-0.009*clamp(floor(w.xz/0.009+0.5),vec2(-6,-4),vec2(6,4));
    pl=max(pl,-(max(length(g)-0.0032,abs(w.y)-0.004))); if(i<3||gripPhase(uTime).y<1.45) { if(pl<r.x) r=vec2(pl,3.0); } }
  // gradilla de viales de vidrio
  for(int i=0;i<6;i++){ float v=sdCylY(p-vec3(-0.25+float(i)*0.05,0.92,0.45),0.012,0.055); if(v<r.x) r=vec2(v,6.0); }
  // brazo
  vec3 sh,el,wr; arm(uTime,sh,el,wr);
  float b0=sdCylY(p-BASE-vec3(0,0.06,0),0.12,0.06); float b1=sdCylY(p-BASE-vec3(0,0.15,0),0.08,0.08);
  float a=min(b0,b1); a=min(a,sdCapsule(p,BASE+vec3(0,0.12,0),sh,0.065));
  a=min(a,sdCapsule(p,sh,el,0.055)); a=min(a,sdCapsule(p,el,wr,0.045));
  a=min(a,length(p-sh)-0.085); a=min(a,length(p-el)-0.07);
  vec3 gp=wr-vec3(0.0,0.16,0.0); a=min(a,sdCapsule(p,wr,gp+vec3(0,0.05,0),0.03));
  float open=1.0-gripPhase(uTime).x; float fw=0.075+0.02*open;
  a=min(a,sdBox(p-gp-vec3(fw,0.0,0.0),vec3(0.008,0.04,0.025))); a=min(a,sdBox(p-gp+vec3(fw,0.0,0.0),vec3(0.008,0.04,0.025)));
  if(a<r.x) r=vec2(a,4.0);
  // placa transportada (sólo mientras la pinza está cerrada)
  if(gripPhase(uTime).x>0.5){ float pl=sdRBox(p-gp+vec3(0,0.01,0),vec3(0.064,0.0072,0.043),0.002); if(pl<r.x) r=vec2(pl,3.0); }
  return r; }

vec3 nrm(vec3 p){ vec2 e=vec2(0.0007,-0.0007); return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x); }
float ao(vec3 p, vec3 n){ float o=0.0; for(int i=1;i<=5;i++){ float h=0.04*float(i); o+=(h-map(p+n*h).x)/float(i); } return saturate(1.0-o*3.0); }
float softSh(vec3 p, vec3 L){ float r=1.0,t=0.01; for(int i=0;i<40;i++){ float h=map(p+L*t).x; r=min(r,6.0*h/t); t+=clamp(h,0.01,0.2); if(r<0.0||t>3.0) break; } return saturate(r); }

void main(){
  vec3 ro; vec3 rd=camRay(uv,ro);
  float t=0.02; float m=-1.0;
  for(int i=0;i<200;i++){ vec2 h=map(ro+rd*t); m=h.y; if(abs(h.x)<0.0002*t) break; t+=h.x*0.9; if(t>12.0){ m=-1.0; break; } }
  vec3 col=vec3(0.05,0.055,0.06); float depth=12.0;
  if(m>=0.0){
    vec3 p=ro+rd*t; vec3 n=nrm(p); vec3 v=-rd; depth=camDepth(p);
    vec3 alb=vec3(0.75); float rough=0.5, metal=0.0;
    if(m<0.5){ alb=vec3(0.42,0.43,0.45); rough=0.35; }                                // resina epoxi del suelo
    else if(m<1.5){ alb=(p.y>0.87||abs(p.z+0.62)<0.05)?vec3(0.30,0.32,0.35):vec3(0.62,0.63,0.65); rough=0.45; }                           // superficies HPL blancas
    else if(m<2.5){ alb=vec3(0.18,0.19,0.21); rough=0.4; }                            // carcasas de instrumentos
    else if(m<3.5){ alb=vec3(0.85,0.86,0.9); rough=0.2; }                             // poliestireno de placa
    else if(m<4.5){ alb=vec3(0.88,0.88,0.86); rough=0.32; float stripe=step(0.5,fract(p.y*6.0)); }  // brazo (pintura)
    else { alb=vec3(0.9); rough=0.05; }                                                 // vidrio (aprox. opaco con reflejo)
    vec3 acc=vec3(0.0);
    for(int k=0;k<3;k++){ vec3 Lp=vec3(-0.8+0.8*float(k),2.75,0.4); vec3 L=Lp-p; float dl=length(L); L/=dl;
      acc+=brdf(n,v,L,alb,max(rough,0.2),metal)*vec3(1.0,0.98,0.95)*7.0/(dl*dl)*softSh(p+n*0.003,L); }
    float o=ao(p,n);
    acc+=alb*vec3(0.45,0.52,0.62)*0.12*o*(0.6+0.4*n.y);
    if(m>5.5){ vec3 rr=reflect(rd,n); acc+=vec3(0.9,0.92,1.0)*0.12+vec3(2.0)*smoothstep(0.9,0.98,rr.y)*0.4; }
    // estado del lector: LED de lectura activo mientras la placa está dentro (cerca de B)
    if(m>1.5&&m<2.5&&length(p-vec3(0.05,0.98,1.07))<0.02) acc+=vec3(0.1,1.0,0.4)*3.0*step(5.6,gripPhase(uTime).y)*step(gripPhase(uTime).y,6.4);
    // tira LED de servicio en la pared del fondo (luz práctica fría, 6 500 K) y su reflejo difuso en la mesa
    if(m>0.5&&m<1.5&&p.z<-0.58&&abs(p.y-1.55)<0.012) acc+=vec3(0.75,0.88,1.0)*6.0;
    acc+=alb*vec3(0.5,0.7,1.0)*0.35*exp(-abs(p.y-1.55)*4.0)*exp(-max(p.z+0.6,0.0)*3.0)*step(0.5,m);
    col=acc;
    if(any(isnan(col))||any(isinf(col))) col=alb*0.1;
  }
  frag=vec4(col,depth);
}
