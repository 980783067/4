"""真实米制几何；用求解器位置驱动物体，不手绘物理轨迹。"""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
d=Path(sys.argv[sys.argv.index('--')+1]);sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from realism_lib import configure,material,hdri,camera,area,cube
j=json.loads((d/'trajectory.json').read_text());r=j['radius_m'];h=j['height_m']
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
configure(s,1080,1920,128,motion=False);s.unit_settings.system='METRIC';s.gravity=(0,0,-j['gravity_m_s2'])
s.frame_start=1;s.frame_end=len(j['trajectory'])
steel=material('钢球-程序化表面',(.55,.57,.60),1,.23,0.000015)
floor=material('混凝土实验台',(.22,.21,.19),0,.74,.0002)
cube('水平地面',(0,0,-.025),(4,4,.05),floor,.005)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=(0,0,h+r));o=bpy.context.object;o.name='钢球';o.data.materials.append(steel)
for p in o.data.polygons:p.use_smooth=True
o['mass_kg']=j['mass_kg'];o['radius_m']=r
for i,row in enumerate(j['trajectory'],1):
 o.location.z=row['z_m'];o.keyframe_insert(data_path='location',frame=i)
for f in o.animation_data.action.fcurves:
 for key in f.keyframe_points:key.interpolation='LINEAR'
# 真实比例刻度尺，固定摄影机让运动可比较。
mat=material('阳极氧化铝尺',(.08,.085,.095),.65,.4,0)
mark=material('白色刻度',(.8,.8,.8),0,.6,0)
cube('刻度尺',(-3*r,0,(h+2*r)/2),(.035,.018,h+2*r),mat,.001)
for i in range(int((h+2*r)/.05)+1):
 cube('刻线',(-3*r,.011,i*.05),(.028 if i%2==0 else .014,.003,.0016),mark,0)
hdri(s,.65);target=(0,0,(h+2*r)/2)
c=camera(s,(.42*(h+.4),2.4*(h+.4),target[2]+.10),target,48,8)
c.data.dof.use_dof=True
area('主柔光',(1,1,2),target,100,1);area('轮廓光',(-1,-.6,1.6),target,80,.8)
s['physics_time_s']=j['impact_time_s'];s['display_time']='retimed for narration';s['motion_blur_note']='disabled on retimed source; avoid incorrect shutter timing'
# 直接检查 Blender 实际物体轨迹与求解数据相符。
for i,row in enumerate(j['trajectory'],1):
 s.frame_set(i);assert abs(o.location.z-row['z_m'])<1e-6
from auto_camera.director import direct
direct(s,[o],d/'camera-report.json',context_points=[Vector((-3*r,0,0)),Vector((-3*r,0,h+2*r)),Vector((0,0,0))])
s.frame_set(1);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(d/'scene.blend'))
