"""圆电流环轴向磁场；矢量符号并非可见光线。"""
import bpy,pathlib,json
from mathutils import Vector
from realism_lib import *
root=pathlib.Path(__file__).resolve().parents[1]
def build(scene,frames):
 d=json.loads((root/'science/tests/magnetic/data.json').read_text());hdri(scene,.45)
 copper=material('铜导线',(.65,.26,.08),.92,.25,0);blue=material('磁场矢量示意',(.04,.3,.7),.15,.36,0)
 bpy.ops.mesh.primitive_torus_add(major_radius=d['radius_m']*10,minor_radius=.023,major_segments=96,minor_segments=12)
 o=bpy.context.object;o.data.materials.append(copper)
 peak=max(b[2] for b in d['B_T'])
 for i in range(0,len(d['z_m']),5):
  z=d['z_m'][i]*10;length=.22*d['B_T'][i][2]/peak
  bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.018,radius2=0,depth=max(.005,length),location=(0,0,z));o=bpy.context.object;o.data.materials.append(blue)
 area('柔光',(2,-3,4),(0,0,0),180,3);camera(scene,(3,-4,2.1),(0,0,0),46,8)
 scene['physics_model']='Magnetostatic circular current loop; scaled geometry and axial vector symbols.'
