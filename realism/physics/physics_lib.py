"""物理模型工具：SI 单位；参数是示例，不是未经测量的实物标定。"""
import bpy, math
from pathlib import Path
def setup(scene,frames):
 scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
 scene.gravity=(0,0,-9.80665);scene.frame_start=1;scene.frame_end=frames
def rigid(obj,active=True,mass=1,friction=.5,restitution=.0,shape='BOX'):
 bpy.context.view_layer.objects.active=obj
 obj.select_set(True)
 bpy.ops.rigidbody.object_add()
 r=obj.rigid_body;r.type='ACTIVE' if active else 'PASSIVE';r.mass=mass;r.friction=friction;r.restitution=restitution;r.collision_shape=shape
 r.use_margin=True;r.collision_margin=.001
 if active:r.linear_damping=0;r.angular_damping=0;r.use_deactivation=False
 obj.select_set(False);return r
def rigid_world(scene,frames):
 w=scene.rigidbody_world;w.substeps_per_frame=12;w.solver_iterations=40;w.point_cache.frame_start=1;w.point_cache.frame_end=frames
def bake_point(scene,cache):
 # Blender 内置缓存；必须顺序求解，不能任意跳帧。
 scene.frame_set(1)
 with bpy.context.temp_override(point_cache=cache):
  bpy.ops.ptcache.bake(bake=True)
 if not cache.is_baked:raise RuntimeError('物理缓存未烘焙')
def liquid_domain(obj,cache,frames,res=24):
 m=obj.modifiers.new('Mantaflow 液体域','FLUID');m.fluid_type='DOMAIN'
 d=m.domain_settings;d.domain_type='LIQUID';d.resolution_max=res;d.cache_type='MODULAR'
 d.cache_directory=str(Path(cache).resolve());d.cache_frame_start=1;d.cache_frame_end=frames;d.use_mesh=True
 return m
def liquid_flow(obj):
 m=obj.modifiers.new('液体初始体积','FLUID');m.fluid_type='FLOW';s=m.flow_settings;s.flow_type='LIQUID';s.flow_behavior='GEOMETRY';return m
def liquid_effector(obj):
 m=obj.modifiers.new('液体碰撞体','FLUID');m.fluid_type='EFFECTOR';return m
def bake_liquid(scene,obj):
 bpy.context.view_layer.objects.active=obj
 obj.select_set(True);scene.frame_set(1)
 bpy.ops.fluid.bake_data();bpy.ops.fluid.bake_mesh()
 obj.select_set(False)
