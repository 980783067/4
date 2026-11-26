"""导入本次 OpenFOAM ASCII 规则六面体网格及速度场，不推测单元顺序。"""
import re,json,math
from pathlib import Path
base=Path(__file__).resolve().parent/'tests/openfoam-cavity';mesh=base/'constant/polyMesh'
def entries(path,field=False):
 s=path.read_text()
 s=re.sub(r'/\*.*?\*/|//[^\n]*','',s,flags=re.S)
 if field:s=s.split('internalField',1)[1]
 else:s=s.split('}',1)[1]
 m=re.search(r'(\d+)\s*\(\s*(.*?)\n\s*\)',s,re.S)
 if not m:raise ValueError(str(path))
 n=int(m[1]);rows=[l.strip() for l in m[2].splitlines() if l.strip()];assert len(rows)==n,(path,len(rows),n)
 return rows
points=[list(map(float,x.strip('()').split())) for x in entries(mesh/'points')]
faces=[list(map(int,x.split('(',1)[1].rstrip(')').split())) for x in entries(mesh/'faces')]
owner=list(map(int,entries(mesh/'owner')));neigh=list(map(int,entries(mesh/'neighbour')))
n=max(owner+neigh)+1;cells=[set() for _ in range(n)]
for i,face in enumerate(faces):
 cells[owner[i]].update(face)
 if i<len(neigh):cells[neigh[i]].update(face)
assert all(len(c)==8 for c in cells)
centres=[[sum(points[j][k] for j in c)/len(c) for k in range(3)] for c in cells]
rows=[]
for t in sorted((p for p in base.iterdir() if re.fullmatch(r'\d+(\.\d+)?',p.name) and p.name!='0'),key=lambda p:float(p.name)):
 if not (t/'U').is_file():continue
 u=[list(map(float,x.strip('()').split())) for x in entries(t/'U',True)]
 assert len(u)==n and all(len(v)==3 and all(map(math.isfinite,v)) for v in u)
 rows.append({'time':float(t.name),'velocity':u})
assert rows and rows[-1]['time']==.5
speed=max(math.sqrt(sum(x*x for x in v)) for v in rows[-1]['velocity'])
(base/'field.json').write_text(json.dumps({'centres_m':centres,'frames':rows,'units':'m/s','mesh':'20x20x1'},separators=(',',':')))
(base/'report.json').write_text(json.dumps({'status':'verified','solver':'icoFoam v2406','cells':n,'final_time_s':rows[-1]['time'],'saved_fields':len(rows),'max_cell_speed_m_s':speed},indent=2))
print('OPENFOAM_FIELD_VERIFIED',n,speed)
