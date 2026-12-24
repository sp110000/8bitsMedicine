// Escena B / P03 — Valle del río Aurel en Thalassa, hora dorada. Unidades: metros.
// Física: campo de alturas por erosión aproximada (fbm con derivadas atenuadas), valle fluvial tallado,
// agua con Fresnel y reflexión del cielo, sombras del sol por marcha de rayos, perspectiva aérea
// (extinción + dispersión en función de la distancia), bosque como dosel con altura y rugosidad propias.
const vec3 SUN = normalize(vec3(0.75,0.16,-0.45));
const float WATER = 2.0;

float terrainH(vec2 p){
  vec2 q=p*0.0016; float a=0.0, b=1.0, s=0.0; vec2 d=vec2(0.0); mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<9;i++){ // fbm con atenuación por pendiente acumulada (aspecto de erosión, I. Quílez)
    vec2 i0=floor(q), f=fract(q); vec2 u=f*f*(3.0-2.0*f), du=6.0*f*(1.0-f);
    float va=hash12(i0), vb=hash12(i0+vec2(1,0)), vc=hash12(i0+vec2(0,1)), vd=hash12(i0+vec2(1,1));
    float n=va+(vb-va)*u.x+(vc-va)*u.y+(va-vb-vc+vd)*u.x*u.y;
    vec2 dn=du*(vec2(vb-va,vc-va)+(va-vb-vc+vd)*u.yx);
    d+=dn; s+=b*n/(1.0+dot(d,d)); b*=0.5; q=m*q; }
  float h=s*260.0-40.0;
  float river=p.x-90.0*sin(p.y*0.0021)-40.0*sin(p.y*0.0057+1.0);           // meandros del cauce
  float valley=1.0-exp(-pow(river/110.0,2.0));
  return mix(-6.0, h, valley)+valley*valley*40.0;
}
float canopy(vec2 p, float h, float slope){             // altura del dosel forestal (árboles ~15–25 m)
  float dens=saturate(fbm2(p*0.004,4)*1.8-0.55)*saturate(1.0-(h-140.0)/60.0)*saturate((h-WATER-1.5)/4.0)*saturate(1.0-slope*1.6);
  float crowns=vnoise2(p*0.11)*0.6+vnoise2(p*0.23)*0.4;
  return dens*(10.0+14.0*crowns); }
float mapH(vec2 p, out float tree){ float h=terrainH(p); vec2 e=vec2(2.0,0.0);
  float sl=length(vec2(terrainH(p+e.xy)-h, terrainH(p+e.yx)-h))/2.0; tree=canopy(p,h,sl); return h+tree; }
float mapHfast(vec2 p){ float t; return mapH(p,t); }

float march(vec3 ro, vec3 rd, float tmax){ float t=1.0; for(int i=0;i<200;i++){ vec3 p=ro+rd*t; float tr; float h=p.y-mapH(p.xz,tr);
    if(h<0.004*t||t>tmax) break; t+=h*0.45; } return t; }
float softShadow(vec3 p){ float r=1.0, t=2.0; for(int i=0;i<36;i++){ vec3 q=p+SUN*t; float h=q.y-mapHfast(q.xz);
    r=min(r,10.0*h/t); if(r<0.0) break; t+=clamp(h,3.0,60.0); } return saturate(r); }
vec3 normalAt(vec2 p, float t){ float e=max(0.02*t*0.05,0.25); return normalize(vec3(mapHfast(p-vec2(e,0))-mapHfast(p+vec2(e,0)), 2.0*e, mapHfast(p-vec2(0,e))-mapHfast(p+vec2(0,e)))); }

vec3 shadeGround(vec3 p, vec3 n, vec3 rd, float tree, float t){
  float sh=softShadow(p+n*0.8); vec3 v=-rd;
  vec3 grass=vec3(0.10,0.13,0.035), rock=vec3(0.30,0.27,0.23), sand=vec3(0.26,0.23,0.17), forest=vec3(0.025,0.05,0.018);
  float slope=1.0-n.y; vec3 alb=mix(grass,rock,saturate(slope*3.0-0.6));
  alb=mix(sand,alb,saturate((p.y-WATER-0.6)/2.5)); alb*=0.8+0.4*fbm2(p.xz*0.05,3);
  float isTree=saturate(tree/6.0); alb=mix(alb,forest*(0.7+0.6*vnoise2(p.xz*0.3)),isTree);
  float rough=mix(0.85,0.95,isTree);
  vec3 sunCol=vec3(1.0,0.80,0.58)*7.0; vec3 skyAmb=vec3(0.30,0.42,0.62)*0.9;
  float ao=saturate(0.55+0.45*n.y)*mix(1.0,0.75,isTree);
  vec3 c=brdf(n,v,SUN,alb,rough,0.0)*sunCol*sh + alb*skyAmb*ao + alb*vec3(0.20,0.14,0.08)*saturate(-n.y*0.5+0.4)*0.4;
  return c; }

vec3 aerial(vec3 col, vec3 rd, float t){        // extinción + dispersión dentro de la atmósfera baja
  vec3 ext=exp(-t*vec3(0.000045,0.000075,0.00013)*0.8); vec3 ins=skyColor(normalize(vec3(rd.x,0.05,rd.z)),SUN)*1.4;
  float sunAmt=pow(saturate(dot(rd,SUN)),8.0); ins+=vec3(1.0,0.7,0.4)*sunAmt*0.5;
  return col*ext+ins*(1.0-ext); }

void main(){
  vec3 ro; vec3 rd=camRay(uv,ro);
  vec3 sky=skyColor(rd,SUN)*1.6; float sd=dot(rd,SUN);
  sky+=vec3(1.0,0.85,0.6)*smoothstep(0.99955,0.9998,sd)*80.0;              // disco solar
  // nubes altas (cúmulos dispersos), plano a 2 km
  if(rd.y>0.0){ float tc=(2000.0-ro.y)/rd.y; vec2 cp=(ro+rd*tc).xz*0.0006+vec2(uTime*0.004,0.0);
    float cl=saturate((fbm2(cp,6)-0.55)*3.0); vec3 cc=mix(vec3(0.55,0.5,0.55),vec3(1.4,1.05,0.75),saturate(sd*0.5+0.5));
    sky=mix(sky,cc,cl*saturate(rd.y*8.0)); }
  float tmax=9000.0; float tw=(WATER-ro.y)/rd.y; bool hitW=(rd.y<0.0);
  float t=march(ro,rd,tmax); vec3 col; float depth;
  if(hitW && tw<t){                                                         // superficie del río/lago
    vec3 p=ro+rd*tw; vec2 wv=p.xz*0.35+vec2(uTime*0.6,uTime*0.25);
    vec3 n=normalize(vec3((vnoise2(wv)-0.5)*0.035,1.0,(vnoise2(wv*1.7+3.0)-0.5)*0.035));
    vec3 rr=reflect(rd,n); float fr=0.02+0.98*pow(1.0-saturate(dot(n,-rd)),5.0);
    float tr2=march(p+vec3(0,0.2,0),rr,3000.0); vec3 refl=skyColor(rr,SUN)*1.6;
    if(tr2<3000.0){ vec3 q=p+rr*tr2; float trr; mapH(q.xz,trr); refl=shadeGround(q,normalAt(q.xz,tr2),rr,trr,tr2)*0.8; }
    refl+=vec3(1.0,0.8,0.55)*pow(saturate(dot(rr,SUN)),900.0)*60.0;
    vec3 body=vec3(0.01,0.03,0.025);
    col=mix(body,refl,fr); depth=camDepth(p); col=aerial(col,rd,tw);
  } else if(t<tmax){
    vec3 p=ro+rd*t; float tree; mapH(p.xz,tree); vec3 n=normalAt(p.xz,t);
    col=shadeGround(p,n,rd,tree,t); depth=camDepth(p); col=aerial(col,rd,t);
  } else { col=sky; depth=1e5; }
  frag=vec4(col,depth);
}
