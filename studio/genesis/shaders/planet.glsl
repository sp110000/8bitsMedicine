// Escena A / P01 — «Thalassa» vista desde órbita. Unidades: radio planetario = 1 (≈ 6 300 km).
// Física representada: iluminación solar direccional, terminador, brillo especular del océano (Fresnel),
// nubes con sombra proyectada, dispersión atmosférica de Rayleigh (azul en el limbo, rojiza en el terminador).
// No hay luces artificiales: en P01 la civilización aún no existe.
const vec3 SUN = normalize(vec3(-0.85,0.30,0.55));
const float RA = 1.025;   // cáscara atmosférica (escala exagerada ~2x por legibilidad: decisión narrativa declarada)

vec2 sph(vec3 ro, vec3 rd, float r){ float b=dot(ro,rd); float c=dot(ro,ro)-r*r; float h=b*b-c;
  if(h<0.0) return vec2(-1.0); h=sqrt(h); return vec2(-b-h,-b+h); }
mat3 rotY(float a){ float c=cos(a), s=sin(a); return mat3(c,0,-s, 0,1,0, s,0,c); }

float continents(vec3 p){                       // altura relativa; >0.0 tierra emergida
  vec3 q=p*1.6; vec3 w=vec3(fbm3(q+3.1,4),fbm3(q+7.7,4),fbm3(q+1.3,4));
  float h=fbm3(q*1.1+w*1.4,7)-0.52; return h; }
vec3 landColor(vec3 p, float h, float lat){
  float dry=fbm3(p*4.0+11.0,4);                 // aridez: desiertos en latitudes subtropicales (celdas de Hadley)
  float sub=exp(-pow((abs(lat)-0.42)/0.14,2.0));
  vec3 forest=vec3(0.035,0.07,0.025), grass=vec3(0.11,0.13,0.05), desert=vec3(0.36,0.27,0.16), rock=vec3(0.22,0.19,0.16);
  vec3 c=mix(forest,grass,saturate(dry*1.6-0.4)); c=mix(c,desert,saturate(sub*1.4*dry-0.25));
  c=mix(c,rock,saturate((h-0.12)*6.0)); float ice=saturate((abs(lat)-0.80)*10.0)+saturate((h-0.2)*8.0);
  return mix(c,vec3(0.75,0.78,0.82),saturate(ice)); }

void main(){
  vec3 ro; vec3 rd=camRay(uv,ro);
  float rot=uTime*0.012+uP0; mat3 R=rotY(rot);
  vec3 col=vec3(0.0); float depth=1e4;
  // estrellas (fondo): puntos deterministas; sin parpadeo (no hay atmósfera entre cámara y estrella)
  vec3 sd=rd*420.0; vec3 cell=floor(sd); float st=hash13(cell); if(st>0.9985){ vec3 sp=cell+0.5; float d=length(sd-sp);
    col+=vec3(0.9,0.92,1.0)*exp(-d*d*9.0)*(st-0.9985)*900.0*0.02; }
  vec2 tp=sph(ro,rd,1.0); vec2 ta=sph(ro,rd,RA);
  if(tp.x>0.0){
    vec3 p=ro+rd*tp.x; vec3 n=normalize(p); vec3 lp=R*n; depth=camDepth(p);
    float h=continents(lp); float lat=lp.y; float NoL=dot(n,SUN);
    // nubes: campo fbm advectado lentamente; sombra = muestreo desplazado hacia el sol
    vec3 cq=lp*3.0+vec3(uTime*0.006,0.0,0.0);
    float cl=saturate((fbm3(cq+fbm3(cq*2.0,3),6)-0.50)*2.6); cl*=0.55+0.45*saturate(1.0-abs(lat-0.05)*0.6);
    float csh=saturate((fbm3((R*normalize(p+SUN*0.012))*3.0+vec3(uTime*0.006,0,0),5)-0.50)*2.6);
    vec3 surf; float rough; float spec;
    if(h>0.0){ surf=landColor(lp*3.0,h,lat); rough=0.9; spec=0.0; }
    else { float dpt=saturate(-h*5.0); surf=mix(vec3(0.010,0.045,0.060),vec3(0.004,0.012,0.035),dpt); rough=0.32; spec=1.0; }
    vec3 v=-rd; vec3 lit=brdf(n,v,SUN,surf,rough,0.0)*3.2;
    if(spec>0.0){ vec3 hh=normalize(v+SUN); float gl=pow(saturate(dot(n,hh)),2500.0)*saturate(NoL)*5.0;
      float fr=0.02+0.98*pow(1.0-saturate(dot(n,v)),5.0); lit+=vec3(1.0,0.92,0.8)*gl*(0.4+fr)*(1.0-cl); }
    lit*=1.0-0.65*csh;                                              // sombra de nubes
    vec3 cloud=vec3(0.92)*saturate(NoL*1.1+0.05)*2.4;
    col=mix(lit,cloud,cl);
    // terminador: el día se enrojece por el camino óptico atmosférico más largo
    float tw=saturate(1.0-abs(NoL)*5.0); col+=vec3(0.35,0.12,0.03)*tw*0.18*saturate(NoL+0.2);
  }
  if(ta.y>0.0){                                                    // dispersión simple a lo largo del rayo
    float t0=max(ta.x,0.0); float t1=(tp.x>0.0)?tp.x:ta.y; vec3 acc=vec3(0.0); float optical=0.0;
    vec3 beta=vec3(5.8,13.5,33.1)*0.9;
    for(int i=0;i<10;i++){ float t=mix(t0,t1,(float(i)+0.5)/10.0); vec3 p=ro+rd*t; float hgt=(length(p)-1.0)/(RA-1.0);
      float dens=exp(-hgt*4.0); optical+=dens*(t1-t0)/10.0;
      float sunlit=saturate(dot(normalize(p),SUN)*3.0+0.12);
      acc+=dens*sunlit*exp(-beta*optical*0.06)*(t1-t0)/10.0; }
    float mu=dot(rd,SUN); vec3 scat=acc*beta*0.075*(0.75*(1.0+mu*mu));
    col=col*exp(-beta*optical*0.02)+scat*2.2;
  }
  frag=vec4(col,depth);
}
