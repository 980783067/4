"""真实 OpenFOAM 方腔速度场的可视化，箭头为数据符号，不代表液体表面。"""
import bpy,pathlib,json,math
from mathutils import Vector
from realism_lib import *
root=pathlib.Path(__file__).resolve().parents[1]
def build(scene,frames):
 hdri(scene,.4)
 d=json.loads((root/'advanced/tests/openfoam-cavity/field.json').read_text())
 scale=10;gain=.16
 mat=material('速度方向示意',(.025,.3,.75),.2,.35,0)
 steel=brushed_metal()
 cube('方腔底板',(.5,.5,-.04),(1.06,1.06,.08),steel,.008)
 for x,y,w,h in [(-.02,.5,.04,1.08),(1.02,.5,.04,1.08),(.5,-.02,1.08,.04),(.5,1.02,1.08,.04)]:
  cube('容器边界',(x,y,.02),(w,h,.09),steel,.004)
 # 一格隔一格显示速度符号；位置源自实际网格。
 for idx,p in enumerate(d['centres_m']):
  if idx%2 or (idx//20)%2:continue
  bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.012,radius2=0,depth=1,location=(p[0]*scale,p[1]*scale,.06))
  o=bpy.context.object;o.name='CFD速度向量';o.data.materials.append(mat);o.rotation_mode='QUATERNION'
  for f in range(1,frames+1):
   t=d['frames'][0]['time']+(d['frames'][-1]['time']-d['frames'][0]['time'])*(f-1)/max(1,frames-1)
   rows=d['frames'];a=b=rows[-1]
   for x,y in zip(rows,rows[1:]):
    if x['time']<=t<=y['time']:a,b=x,y;break
   frac=(t-a['time'])/(b['time']-a['time']) if b['time']>a['time'] else 0
   v=Vector([x+(y-x)*frac for x,y in zip(a['velocity'][idx],b['velocity'][idx])])
   o.rotation_quaternion=v.to_track_quat('Z','Y') if v.length>1e-10 else (1,0,0,0);o.scale.z=max(.001,v.length*gain)
   o.keyframe_insert('rotation_quaternion',frame=f);o.keyframe_insert('scale',frame=f)
 area('主灯',(0,-2,3),(.5,.5,0),150,2);camera(scene,(1.9,-2.5,3.1),(.5,.5,0),55,8)
 scene['physics_model']='OpenFOAM v2406 icoFoam velocity field; symbolic arrows, scaled geometry and arrow length, interpolated saved samples.'
