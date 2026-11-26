"""将外部数值求解器的结果映射到 Blender。严格区分计算轨迹与显示比例。"""
import json,math
from pathlib import Path
def read_particle_trajectory(path):
 rows=json.loads(Path(path).read_text());assert len(rows)>=2
 n=len(rows[0]['positions']);assert n>0
 for i,r in enumerate(rows):
  assert len(r['positions'])==n
  assert all(len(p)==3 and all(math.isfinite(v) for v in p) for p in r['positions'])
  if i:assert r['time']>rows[i-1]['time']
 return rows
def sample_particle_positions(rows,t):
 if t<=rows[0]['time']:return rows[0]['positions']
 if t>=rows[-1]['time']:return rows[-1]['positions']
 for a,b in zip(rows,rows[1:]):
  if a['time']<=t<=b['time']:
   f=(t-a['time'])/(b['time']-a['time'])
   return [[x+(y-x)*f for x,y in zip(p,q)] for p,q in zip(a['positions'],b['positions'])]
def read_elastic_report(path):
 d=json.loads(Path(path).read_text());assert d['status']=='verified'
 u=d['displacement_m'];assert math.isfinite(u)
 return u
