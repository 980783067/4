"""布料在重力下落到球面：实际 Cloth 求解，不把形变写死。"""
import bpy,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'physics'))
from physics_lib import *
from realism_lib import *
def build(scene,frames):
 setup(scene,frames);hdri(scene,.5)
 steel=brushed_metal();cloth=material('织物',(.055,.18,.32),0,.8,.0005)
 base=material('暗灰工作台',(.045,.05,.055),0,.5,0)
 cube('工作台',(0,0,-.05),(3,3,.1),base,.02)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.42,location=(0,0,.43))
 o=bpy.context.object;o.name='碰撞球';o.data.materials.append(steel)
 for p in o.data.polygons:p.use_smooth=True
 o.modifiers.new('碰撞','COLLISION')
 bpy.ops.mesh.primitive_grid_add(x_subdivisions=25,y_subdivisions=25,size=1.5,location=(0,0,1.10))
 c=bpy.context.object;c.name='织物样品';c.data.materials.append(cloth)
 m=c.modifiers.new('布料物理','CLOTH');s=m.settings;s.quality=8;s.mass=.25;s.tension_stiffness=20;s.compression_stiffness=20;s.shear_stiffness=12;s.bending_stiffness=.4
 m.collision_settings.use_collision=True;m.collision_settings.distance_min=.005
 m.point_cache.frame_start=1;m.point_cache.frame_end=frames
 for p in c.data.polygons:p.use_smooth=True
 t=c.modifiers.new('厚度','SOLIDIFY');t.thickness=.002
 area('柔光箱',(0,-2,3),(0,0,.5),220,2);camera(scene,(2,-3,2),(0,0,.65),50,8)
 scene['physics_model']='Blender cloth mass-spring approximation; fabric parameters illustrative.'
def prepare(scene,frames,cache):
 c=bpy.data.objects['织物样品'];bpy.context.view_layer.objects.active=c
 bake_point(scene,c.modifiers['布料物理'].point_cache)
def measure(scene,frames):
 rows=[];c=bpy.data.objects['织物样品']
 for f in (1,frames//2,frames):
  scene.frame_set(f);o=c.evaluated_get(bpy.context.evaluated_depsgraph_get());v=[(o.matrix_world@p.co).z for p in o.data.vertices]
  rows.append([f,min(v),max(v)])
 scene.frame_set(1);return rows
