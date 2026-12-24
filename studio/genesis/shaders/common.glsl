// GÉNESIS — biblioteca GLSL común (BySP Studios).
// Salida de cada escena: vec4(radiancia lineal HDR, profundidad de cámara en metros).
// El tonemapping, la profundidad de campo, el grano y la gradación se hacen después (post.py),
// para que la imagen de la escena sea físicamente lineal y comparable entre episodios.
#version 330
in vec2 uv; out vec4 frag;
uniform vec2 uRes; uniform float uTime; uniform vec3 uEye; uniform vec3 uTarget; uniform float uFov;
uniform float uRoll; uniform vec2 uJitter; uniform float uP0; uniform float uP1; uniform float uP2;

#define PI 3.14159265359
float saturate(float x){ return clamp(x,0.0,1.0); }

// ---------- ruido determinista (sin texturas: reproducible bit a bit en CPU y GPU razonables)
float hash11(float p){ p=fract(p*0.1031); p*=p+33.33; p*=p+p; return fract(p); }
float hash12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*0.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float hash13(vec3 p3){ p3=fract(p3*0.1031); p3+=dot(p3,p3.zyx+31.32); return fract((p3.x+p3.y)*p3.z); }
vec2 hash22(vec2 p){ vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yzx+33.33); return fract((p3.xx+p3.yz)*p3.zy); }

float vnoise2(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.0-2.0*f);
  return mix(mix(hash12(i),hash12(i+vec2(1,0)),u.x), mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),u.x),u.y); }
float vnoise3(vec3 p){ vec3 i=floor(p), f=fract(p); vec3 u=f*f*(3.0-2.0*f);
  return mix(mix(mix(hash13(i),hash13(i+vec3(1,0,0)),u.x),mix(hash13(i+vec3(0,1,0)),hash13(i+vec3(1,1,0)),u.x),u.y),
             mix(mix(hash13(i+vec3(0,0,1)),hash13(i+vec3(1,0,1)),u.x),mix(hash13(i+vec3(0,1,1)),hash13(i+vec3(1,1,1)),u.x),u.y),u.z); }
float fbm2(vec2 p, int o){ float a=0.5, s=0.0; mat2 m=mat2(1.6,1.2,-1.2,1.6);
  for(int i=0;i<12;i++){ if(i>=o) break; s+=a*vnoise2(p); p=m*p; a*=0.5; } return s; }
float fbm3(vec3 p, int o){ float a=0.5, s=0.0;
  for(int i=0;i<10;i++){ if(i>=o) break; s+=a*vnoise3(p); p=p*2.03+vec3(1.7,9.2,3.1); a*=0.5; } return s; }

// ---------- cámara física (estenopeica, fov vertical en grados)
vec3 camRay(vec2 fragUV, out vec3 ro){
  vec2 p=(fragUV*uRes+uJitter-0.5*uRes)/uRes.y;
  vec3 f=normalize(uTarget-uEye); vec3 up=vec3(sin(uRoll),cos(uRoll),0.0);
  vec3 r=normalize(cross(f,up)); vec3 u=cross(r,f);
  float k=tan(radians(uFov)*0.5)*2.0; ro=uEye; return normalize(f+k*(p.x*r+p.y*u));
}
float camDepth(vec3 p){ return dot(p-uEye, normalize(uTarget-uEye)); }

// ---------- sombreado físico: GGX + Smith + Schlick (BRDF microfacetas estándar)
float D_GGX(float NoH,float a){ float a2=a*a; float d=NoH*NoH*(a2-1.0)+1.0; return a2/(PI*d*d); }
float V_Smith(float NoV,float NoL,float a){ float k=a*0.5; return 0.25/((NoV*(1.0-k)+k)*(NoL*(1.0-k)+k)); }
vec3 F_Schlick(vec3 f0,float VoH){ return f0+(1.0-f0)*pow(1.0-VoH,5.0); }
vec3 brdf(vec3 n,vec3 v,vec3 l,vec3 albedo,float rough,float metal){
  vec3 h=normalize(v+l); float NoL=saturate(dot(n,l)), NoV=max(dot(n,v),1e-3), NoH=saturate(dot(n,h)), VoH=saturate(dot(v,h));
  float a=max(rough*rough,0.002); vec3 f0=mix(vec3(0.04),albedo,metal); vec3 F=F_Schlick(f0,VoH);
  vec3 spec=D_GGX(NoH,a)*V_Smith(NoV,NoL,a)*F; vec3 diff=(1.0-F)*(1.0-metal)*albedo/PI;
  return (diff+spec)*NoL;
}
// cielo de dispersión simple: espesor óptico de Rayleigh ∝ λ^-4 por masa de aire; Mie (Henyey-Greenstein g=0.76).
// Radiancia relativa (la exposición absoluta la fija post.py).
vec3 skyColor(vec3 rd, vec3 sun){
  vec3 beta=vec3(0.058,0.135,0.331); float mu=dot(rd,sun);
  float m=1.0/(max(rd.y,0.0)+0.035);                      // masa de aire de la línea de visión
  float ms=1.0/(max(sun.y,0.0)+0.045);                    // masa de aire del rayo solar
  vec3 sunT=exp(-beta*ms*0.9);                            // el sol se enrojece cerca del horizonte
  vec3 ray=(1.0-exp(-beta*m))*(0.75*(1.0+mu*mu));
  float g=0.76; float mie=(1.0-g*g)/(4.0*PI*pow(1.0+g*g-2.0*g*mu,1.5))*(1.0-exp(-0.02*m))*1.5;
  return (ray*sunT*1.3+mie*sunT)*(0.15+0.85*saturate(sun.y*5.0+0.4));
}
