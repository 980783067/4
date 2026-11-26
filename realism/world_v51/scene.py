"""物理轨迹驱动户外写实场景。"""
import bpy,sys,json
from pathlib import Path
d=Path(sys.argv[sys.argv.index('--')+1]);root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'world_v51')]
from realism_lib import configure,camera,cube
from environment import daylight,pbr,LIB
j=json.loads((d/'trajectory.json').read_text());p=j['parameters']
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;configure(s,1080,1920,128,motion=False);s.unit_settings.system='METRIC';s.gravity=(0,0,-9.80665);s.frame_end=241
materials={k:pbr(k) for k in LIB}
daylight(s)
cube('岩石地面',(0,0,-.035),(2,2,.07),materials['rock'],.003)
cube('周围泥土',(0,0,-.12),(20,20,.10),materials['soil'],0)
if j['profile']=='outdoor-bounce':
 r=p['radius_m'];h=p['height_m'];bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r);o=bpy.context.object;o.data.materials.append(materials['steel'])
 for f in o.data.polygons:f.use_smooth=True
 target=(0,0,(h+2*r)/2);camera(s,(.6,2.1*(h+.4),target[2]+.13),target,47,8)
else:
 o=cube('木块',(0,0,.03),(.12,.08,.06),materials['wood'],.001);camera(s,(.55,.85,.35),(0,0,.035),47,8)
o.name='求解器驱动物体'
for i,row in enumerate(j['trajectory'],1):
 o.location=row['position_m'];o.keyframe_insert(data_path='location',frame=i)
for f in o.animation_data.action.fcurves:
 for key in f.keyframe_points:key.interpolation='LINEAR'
# 材质库保存在工程中，即使此次未用到。
for m in materials.values():m.use_fake_user=True
for i,row in enumerate(j['trajectory'],1):
 s.frame_set(i);assert max(abs(a-b) for a,b in zip(o.location,row['position_m']))<1e-6
from auto_camera.director import direct
from mathutils import Vector
direct(s,[o],d/'camera-report.json',context_points=[Vector((0,0,0))])
from auto_camera.v2 import run as direct_v2
direct_v2(s,o,j,d)
s.frame_set(1);s['simulation_duration_s']=j['duration_s'];s['note']='retimed; idealized model; motion blur disabled to avoid wrong shutter timing'
bpy.ops.wm.save_as_mainfile(filepath=str(d/'scene.blend'))
