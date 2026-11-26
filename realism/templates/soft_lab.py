"""柔体：悬挂网格在重力下弯曲。弹簧参数为教学示例，非实测材料常数。"""
import bpy,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'physics'))
from physics_lib import *
from realism_lib import *
def build(scene,frames):
 setup(scene,frames);hdri(scene,.45)
 mat=material('柔性聚合物',(.08,.30,.16),0,.36,0)
 steel=brushed_metal()
 cube('固定梁',(-.55,0,.9),(.12,.6,.15),steel,.01)
 bpy.ops.mesh.primitive_grid_add(x_subdivisions=17,y_subdivisions=7,size=1,location=(0,0,.9))
 o=bpy.context.object;o.name='弹性薄片';o.scale=(.55,.25,1);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 vg=o.vertex_groups.new(name='固定边')
 xmin=min(v.co.x for v in o.data.vertices); pinned=[v.index for v in o.data.vertices if v.co.x<xmin+1e-5];assert pinned;vg.add(list(range(len(o.data.vertices))),0,'REPLACE');vg.add(pinned,1,'REPLACE')
 m=o.modifiers.new('Soft Body 求解器','SOFT_BODY');s=m.settings;s.use_goal=True;s.vertex_group_goal=vg.name;s.goal_default=1;s.goal_min=0;s.goal_max=1;s.goal_spring=.99999;s.use_edges=True;s.pull=.8;s.push=.8;s.bend=2;s.mass=.2;s.friction=.5
 m.point_cache.frame_start=1;m.point_cache.frame_end=frames
 t=o.modifiers.new('厚度','SOLIDIFY');t.thickness=.012
 area('主灯',(0,-2,3),(0,0,.7),100,2);camera(scene,(1.5,-2.8,1.6),(0,0,.7),55,8)
 scene['physics_model']='Blender Soft Body mass-spring thin sheet with fixed edge; qualitative elasticity, not FEM.'
def prepare(scene,frames,cache):
 o=bpy.data.objects['弹性薄片'];bpy.context.view_layer.objects.active=o;bake_point(scene,o.modifiers[0].point_cache)
def measure(scene,frames):
 o=bpy.data.objects['弹性薄片'];rows=[]
 for f in sorted(set([1,max(1,frames//2),frames])):
  scene.frame_set(f);e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());v=[(e.matrix_world@p.co).z for p in e.data.vertices];rows.append([f,min(v),max(v)])
 scene.frame_set(1);return rows
