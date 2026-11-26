"""低网格液体坠落：Mantaflow，需先烘焙数据与液面网格。"""
import bpy,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'physics'))
from physics_lib import *
from realism_lib import *
def build(scene,frames):
 setup(scene,frames);hdri(scene,.5)
 water=material('水',(.93,.98,1),0,.08,0)
 p=water.node_tree.nodes.get('Principled BSDF');p.inputs['Transmission'].default_value=1;p.inputs['IOR'].default_value=1.333
 dark=material('底座',(.06,.07,.08),.05,.3,0)
 cube('摄影台',(0,0,-.08),(2,2,.16),dark,.02)
 domain=cube('液体域',(0,0,.65),(1.1,.8,1.2),water,0)
 liquid_domain(domain,'/tmp/concat-liquid-unused',frames,24)
 drop=cube('初始液体',(0,0,.95),(.28,.28,.30),water,0);liquid_flow(drop);drop.hide_render=True
 area('主光',(1,-2,3),(0,0,.5),200,2);camera(scene,(2,-3,1.8),(0,0,.5),50,8)
 scene['physics_model']='Mantaflow liquid; resolution 24 for acceptance; no experimental fluid calibration.'
def prepare(scene,frames,cache):
 o=bpy.data.objects['液体域'];d=o.modifiers[0].domain_settings;d.cache_directory=str(cache);bake_liquid(scene,o)
def measure(scene,frames):
 o=bpy.data.objects['液体域'];rows=[]
 for f in (1,frames//2,frames):
  scene.frame_set(f);e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());rows.append([f,len(e.data.vertices)])
 scene.frame_set(1);return rows
