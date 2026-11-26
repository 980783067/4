"""Bullet 刚体：摩擦不同的斜坡和弹性球碰撞；几何尺寸以米计。"""
import bpy,math,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'physics'))
from physics_lib import *
from realism_lib import *
def build(scene,frames):
 setup(scene,frames);hdri(scene,.4)
 steel=brushed_metal();gold=material('黄铜',(.62,.35,.1),.85,.25,0)
 dark=material('实验台',(.06,.07,.08),.1,.45,0)
 red=material('红色滑块',(.35,.025,.02),.3,.26,0)
 blue=material('蓝色滑块',(.025,.12,.38),.3,.26,0)
 floor=cube('地面',(0,0,-.06),(16,4,.12),dark,.015);rigid(floor,False,friction=.6,restitution=.8)
 # 相同斜率、质量与几何，改变接触摩擦参数。
 for i,(y,mu,mat) in enumerate([(-.55,.02,blue),(.55,.95,red)]):
  ramp=cube('斜坡'+str(i),(0,y,.52),(2.1,.7,.12),steel,.005);ramp.rotation_euler.y=math.radians(22);rigid(ramp,False,friction=mu)
  b=cube('滑块'+str(i),(-.78,y,1.01),(.17,.17,.17),mat,.002);b.rotation_euler.y=math.radians(22);rigid(b,mass=.5,friction=mu)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=.11,location=(1.35,0,.92))
 b=bpy.context.object;b.name='碰撞钢球';b.data.materials.append(gold)
 for p in b.data.polygons:p.use_smooth=True
 rigid(b,mass=.5,friction=.2,restitution=.75,shape='SPHERE')
 rigid_world(scene,frames)
 area('主灯',(0,-3,5),(0,0,.3),400,3);camera(scene,(3,-4,3.1),(0,0,.35),39,8)
 scene['physics_model']='Bullet rigid-body; Coulomb friction coefficients illustrative; restitution numerical, not measured.'
def prepare(scene,frames,cache):
 bake_point(scene,scene.rigidbody_world.point_cache)
def measure(scene,frames):
 rows=[]
 for f in range(1,frames+1):
  scene.frame_set(f)
  rows.append([f,*[list(bpy.data.objects[n].matrix_world.translation) for n in ['滑块0','滑块1','碰撞钢球']]])
 scene.frame_set(1);return rows
