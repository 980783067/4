"""实物尺寸的单摆；用重力方程 RK4 计算角度，连续改变球的位置，不是静帧推镜。"""
import bpy, math
from mathutils import Vector
from realism_lib import material, brushed_metal, cube, camera, hdri, area, point_at
def cylinder(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);v=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=v.length,location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 for f in o.data.polygons:f.use_smooth=True
 return o
def build(scene,frames):
 # SI 单位，长度以米计；重力摆方程 θ''=-(g/L)sinθ。
 L=.55;g=9.80665;theta=math.radians(35);omega=0.;dt=1/480
 scene.unit_settings.system='METRIC';scene.gravity=(0,0,-g)
 hdri(scene,.45)
 # 降低 HDRI 的重要性采样地图分辨率，不改变其材质与照明来源。
 if hasattr(scene.world.cycles,'sample_map_resolution'):
  scene.world.cycles.sample_map_resolution=128
 steel=brushed_metal('拉丝不锈钢');ball=material('抛光钢球',(.64,.68,.72),.97,.19,0)
 base=material('黑色实验台',(.045,.048,.05),.05,.42,.0001)
 brass=material('黄铜转轴',(.55,.29,.075),.88,.25,.0001)
 cube('实验台',(0,0,-.06),(1.8,1.25,.12),base,.02)
 cube('底座',(0,0,.025),(.88,.47,.05),steel,.015)
 for x in (-.39,.39):
  cylinder('支撑柱',(x,0,.05),(x,0,.83),.021,steel)
  cube('支柱固定座',(x,0,.07),(.10,.10,.04),brass,.008)
 cylinder('横梁',(-.43,0,.82),(.43,0,.82),.023,steel)
 pivot=(0,0,.80)
 cylinder('转轴',(0,-.04,.80),(0,.04,.80),.014,brass)
 bpy.ops.object.empty_add(type='PLAIN_AXES',location=pivot);arm=bpy.context.object;arm.name='单摆角度（数值解）'
 # 杆和球的局部坐标；旋转中心在真实转轴。
 rod=cylinder('细钢杆',(0,0,0),(0,0,-L),.0035,steel);rod.parent=arm
 bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.065,location=(0,0,-L))
 bob=bpy.context.object;bob.name='钢质摆球';bob.parent=arm;bob.data.materials.append(ball)
 for p in bob.data.polygons:p.use_smooth=True
 # 采用非线性单摆方程，而不是简谐运动近似；逐帧记录真实角度。
 def rk(t,w,h):
  a=lambda x:-g/L*math.sin(x)
  k1,l1=w,a(t);k2,l2=w+h*l1/2,a(t+h*k1/2);k3,l3=w+h*l2/2,a(t+h*k2/2);k4,l4=w+h*l3,a(t+h*k3)
  return t+h*(k1+2*k2+2*k3+k4)/6,w+h*(l1+2*l2+2*l3+l4)/6
 fps=scene.render.fps;time=0.;rows=[]
 for f in range(1,frames+1):
  target=(f-1)/fps
  while time<target-1e-10:
   h=min(dt,target-time);theta,omega=rk(theta,omega,h);time+=h
  arm.rotation_euler.y=theta;arm.keyframe_insert(data_path='rotation_euler',frame=f)
  rows.append((target,theta,omega))
 for fc in arm.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 scene['physics_equation']='theta_ddot = -g/L*sin(theta); ideal rigid massless rod, point mass approximation, no drag'
 scene['pendulum_length_m']=L;scene['gravity_m_s2']=g
 import json
 scene['physics_samples']=json.dumps(rows)
 area('主柔光箱',(.25,-.8,1.3),(0,0,.45),45,.65,(1,.94,.84))
 area('冷色轮廓灯',(-.65,.45,.9),(0,0,.4),35,.45,(.78,.88,1))
 c=camera(scene,(.12,-1.75,1.06),(0,0,.43),42,7.1)
 scene.render.use_persistent_data=True
 scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2
