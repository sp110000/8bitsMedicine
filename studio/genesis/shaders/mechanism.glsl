// Escena D / EP11–EP12 — Máquina de diferencias de Thalassa (computación mecánica). Unidades: centímetros.
// Mecanismo representado con rigor cinemático:
//  * Engranajes rectos que engranan: radio primitivo r = m·N/2 (módulo m = 0,25 cm), distancia entre ejes = r1 + r2.
//  * Relación de transmisión ω2 = −ω1·N1/N2 (sentido opuesto). Fase inicial ajustada para que diente encaje en hueco.
//  * Columna de ruedas de dígitos decimales (10 posiciones = 36° por dígito).
//  * Acarreo: un diente único («diente de acarreo») en la rueda de unidades avanza una posición la rueda de decenas
//    por cada vuelta completa: es la suma con acarreo de un sumador decimal mecánico (principio usado por Pascal,
//    Leibniz y Babbage). Aquí: rueda de unidades gira continuamente; la de decenas avanza 36° por vuelta de aquélla.
const float MOD = 0.25;
float sdCyl(vec3 p, float r, float h){ vec2 d=abs(vec2(length(p.xy),p.z))-vec2(r,h); return min(max(d.x,d.y),0.0)+length(max(d,0.0)); }
float sdBox(vec3 p, vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.0))+min(max(q.x,max(q.y,q.z)),0.0); }
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,-s,s,c); }

// engranaje recto con N dientes en el plano XY, eje Z. Perfil de diente trapezoidal (aprox. de evolvente).
float gear(vec3 p, float N, float ang, float th){
  float r=MOD*N*0.5; p.xy=rot(ang)*p.xy;
  float a=atan(p.y,p.x); float seg=2.0*PI/N; float aa=mod(a+seg*0.5,seg)-seg*0.5;
  float rr=length(p.xy); vec2 q=vec2(cos(aa),sin(aa))*rr;
  float tooth=sdBox(vec3(q.x-r,q.y,p.z),vec3(MOD*1.0,MOD*0.42*(1.0-0.35*saturate((q.x-r)/MOD+0.5)),th));
  float body=sdCyl(p,r-MOD*0.9,th);
  float hub=sdCyl(p,r*0.28,th*1.6); float spokes=1e9;
  for(int i=0;i<5;i++){ vec2 sp=rot(float(i)*1.2566)*p.xy; spokes=min(spokes,sdBox(vec3(sp.x-r*0.45,sp.y,p.z),vec3(r*0.4,r*0.07,th*0.7))); }
  float web=max(body,-(sdCyl(p,r*0.78,th*2.0)));                     // llanta
  return min(min(min(web,tooth),hub),spokes) - 0.0; }

vec2 map(vec3 p){
  float t=uTime; float w1=0.9;                                       // rad/s del engranaje motor
  float N1=24.0, N2=40.0, N3=16.0;
  float r1=MOD*N1*0.5, r2=MOD*N2*0.5, r3=MOD*N3*0.5;
  vec2 res=vec2(1e9,-1.0);
  // engranaje motor (latón) en el origen
  float a1=w1*t; float g1=gear(p,N1,a1,0.35); if(g1<res.x) res=vec2(g1,1.0);
  // engranaje conducido (acero) a distancia r1+r2, ω2 = −ω1 N1/N2; fase: medio paso desfasado para engranar
  vec3 c2=vec3(r1+r2,0.0,0.0); float a2=-a1*N1/N2+PI/N2; float g2=gear(p-c2,N2,a2,0.35); if(g2<res.x) res=vec2(g2,2.0);
  // piñón de 16 dientes sobre el primero, a 60°
  vec3 c3=vec3(cos(2.2),sin(2.2),0.0)*(r1+r3); float a3=-a1*N1/N3+PI/N3+(2.2*(1.0+N1/N3)); float g3=gear(p-c3,N3,a3,0.35);
  if(g3<res.x) res=vec2(g3,2.0);
  // ejes
  float ax=min(sdCyl(p-vec3(0,0,-1.5),0.28,2.2),sdCyl(p-c2-vec3(0,0,-1.5),0.28,2.2)); ax=min(ax,sdCyl(p-c3-vec3(0,0,-1.5),0.22,2.2));
  if(ax<res.x) res=vec2(ax,3.0);
  // columna de ruedas de dígitos (eje X), detrás: unidades gira con el motor (1 vuelta = 10 dígitos)
  for(int k=0;k<3;k++){
    float turnsU=a1/(2.0*PI);
    float ang = (k==0)? a1 : ((k==1)? floor(turnsU)*0.6283+0.6283*smoothstep(0.9,1.0,fract(turnsU)) : floor(turnsU/10.0)*0.6283);
    vec3 q=p-vec3(-1.0+float(k)*1.6,-6.5,-2.6); q=q.zyx; q.xy=rot(-ang)*q.xy;   // eje X
    float dw=sdCyl(q,2.0,0.55);
    float aa=mod(atan(q.y,q.x)+0.31415,0.6283)-0.31415; float grooves=abs(length(q.xy)*sin(aa))-0.02;  // divisiones de dígito
    dw=max(dw,-max(grooves,-(length(q.xy)-1.85)));
    if(dw<res.x) res=vec2(dw,4.0+float(k)*0.0); }
  // bastidor de hierro fundido y placa base
  float frame=sdBox(p-vec3(2.0,-2.0,-3.9),vec3(9.0,9.0,0.35)); if(frame<res.x) res=vec2(frame,5.0);
  float pillar=min(sdBox(p-vec3(-4.2,-6.5,-2.6),vec3(0.35,0.35,1.2)),sdBox(p-vec3(4.0,-6.5,-2.6),vec3(0.35,0.35,1.2)));
  pillar=min(pillar,sdCyl((p-vec3(0.0,-6.5,-2.6)).zyx,0.18,4.3)); if(pillar<res.x) res=vec2(pillar,3.0);
  return res; }

vec3 nrm(vec3 p){ vec2 e=vec2(0.0015,-0.0015); return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x); }
float softSh(vec3 p, vec3 L){ float r=1.0,t=0.03; for(int i=0;i<40;i++){ float h=map(p+L*t).x; r=min(r,10.0*h/t); t+=clamp(h,0.02,0.5); if(r<0.0||t>15.0) break; } return saturate(r); }
float ao(vec3 p, vec3 n){ float o=0.0; for(int i=1;i<=5;i++){ float h=0.08*float(i); o+=(h-map(p+n*h).x)/float(i); } return saturate(1.0-o*2.0); }
vec3 env(vec3 r){ // taller iluminado por ventanal: entorno de estudio (ventana cálida + techo oscuro)
  float win=smoothstep(0.55,0.75,r.x)*smoothstep(-0.2,0.2,r.y)*smoothstep(0.9,0.6,abs(r.z));
  return vec3(0.05,0.045,0.04)+vec3(1.6,1.35,1.05)*win*2.0+vec3(0.2,0.18,0.15)*saturate(r.y); }

void main(){
  vec3 ro; vec3 rd=camRay(uv,ro);
  float t=0.1; float m=-1.0;
  for(int i=0;i<180;i++){ vec2 h=map(ro+rd*t); if(abs(h.x)<0.0004*t){ m=h.y; break; } t+=h.x*0.85; if(t>80.0) break; }
  vec3 col=vec3(0.012,0.010,0.009)+0.03*vec3(0.5,0.4,0.3)*saturate(1.0-length(uv-vec2(0.6,0.7))); float depth=80.0;
  if(m>0.0){
    vec3 p=ro+rd*t; vec3 n=nrm(p); vec3 v=-rd; depth=camDepth(p);
    vec3 alb; float rough, metal=1.0;
    float scr=fbm3(p*vec3(30.0,2.0,30.0),3);                         // marcas de mecanizado
    if(m<1.5){ alb=vec3(0.91,0.78,0.42)*0.85; rough=0.28+scr*0.12; }   // latón (f0 medido aprox.)
    else if(m<2.5){ alb=vec3(0.56,0.57,0.58); rough=0.22+scr*0.1; }   // acero
    else if(m<3.5){ alb=vec3(0.62,0.62,0.64); rough=0.15; }           // ejes pulidos
    else if(m<4.5){ alb=vec3(0.80,0.62,0.33); rough=0.35; }           // ruedas de dígitos (bronce)
    else { alb=vec3(0.06,0.06,0.065); rough=0.75; metal=0.6; }        // hierro fundido pintado
    vec3 L=normalize(vec3(0.75,0.45,0.6)); vec3 L2=normalize(vec3(-0.6,0.3,0.4));
    col=brdf(n,v,L,alb,rough,metal)*vec3(1.0,0.86,0.68)*6.0*softSh(p+n*0.01,L);
    col+=brdf(n,v,L2,alb,rough,metal)*vec3(0.55,0.65,0.85)*1.2;
    vec3 rr=reflect(rd,n); vec3 f0=mix(vec3(0.04),alb,metal);
    col+=env(rr)*F_Schlick(f0,saturate(dot(n,v)))*(1.0-rough)*0.9*ao(p,n);
    col+=alb*0.02*ao(p,n);
  }
  frag=vec4(col,depth);
}
