"""Fase A.5 · evalúa la v1.2 FINAL (parámetros del ajuste + ajustes posteriores documentados) con la colocación del ajuste
y guarda el resultado en output/fase_a5/ajuste_v12.json (clave v12_final). Uso: python scripts/fase_a5_evaluar_v12_final.py"""
import sys, json; sys.argv=['x','/dev/null']; sys.path.insert(0,'.')
import numpy as np
src=open('scripts/fase_a5_ajuste_v12.py').read().split('def obj(z):')[0]
src=src.replace('prm = {"heartbeat": False}','prm = {"heartbeat": False, "sinus_dz": SDZ, "outflow_cover": 0.45}')
SDZ=1.8
exec(src)
aj=json.load(open('output/fase_a5/ajuste_v12.json')); p=aj['parametros']; c=aj['colocacion_referencia']
x=np.array([p[k] for k in KEYS]+[c['giro_z'],c['tx'],c['ty']]); r=evaluate(x); print(r)
aj["v12_final"]={"maestro_a_NIH_u":r[0],"NIH_a_maestro_u":r[1],"size_igual_longitud":r[2],
 "nota":"parámetros del ajuste + acoplamiento fijo del cuello (NECK_F=1) + sinus_dz=1,8 (revisión visual) + outflow_cover=0,45 (coherencia interna); misma colocación"}
aj.pop("v12_final_con_cuello_acoplado",None)
json.dump(aj, open('output/fase_a5/ajuste_v12.json','w'), indent=1, ensure_ascii=False)
