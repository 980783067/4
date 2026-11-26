"""Taichi 计算的粒子轨迹转成可渲染网格。样例是无阻力自由落体，不是流体。"""
import bpy,sys,pathlib
from realism_lib import *
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'advanced'))
from import_data import read_particle_trajectory,sample_particle_positions
def build(scene,frames):
 hdri(scene,.5);steel=brushed_metal()
 rows=read_particle_trajectory(root/'advanced/tests/taichi/trajectory.json')
 # 256 个求解点在一条窄线排列；显示为独立小球，直径仅为可视化符号。
 for i,pos in enumerate(rows[0]['positions']):
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.00035,location=pos)
  o=bpy.context.object;o.name='Taichi计算点';o.data.materials.append(steel)
  for f in range(1,frames+1):
   t=(f-1)/scene.render.fps
   o.location=sample_particle_positions(rows,t)[i]
   o.keyframe_insert('location',frame=f)
  for c in o.animation_data.action.fcurves:
   for k in c.keyframe_points:k.interpolation='LINEAR'
 camera(scene,(2,-4,2.2),(.35,0,1.3),65,8)
 scene['physics_model']='Taichi gravity test trajectory; point markers; simulated duration 0.5 s.'
