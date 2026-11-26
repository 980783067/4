"""科学计算数据 -> Blender 几何和材质。热图、箭头、射线、密度色均为数据可视化。"""
import bpy, math, json, pathlib
from mathutils import Vector
from realism_lib import material,cube,camera,area,hdri,brushed_metal
ROOT=pathlib.Path(__file__).resolve().parent
def load(name):return json.loads((ROOT/'tests'/name/'data.json').read_text())
def segment(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);v=b-a
 bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=max(v.length,1e-6),location=(a+b)/2)
 o=bpy.context.object;o.name=name;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);return o
def tint(value):
 a=max(0,min(1,value));return (.04+.88*a,.13+.42*(1-abs(2*a-1)),.75*(1-a)+.025,1)
def animated_color(obj,frames,values):
 mat=obj.data.materials[0];p=mat.node_tree.nodes.get('Principled BSDF');s=p.inputs['Base Color']
 for f in range(1,frames+1):
  q=(f-1)*(len(values)-1)/max(1,frames-1);i=min(len(values)-1,int(q));j=min(i+1,len(values)-1);a=q-i
  s.default_value=tint(values[i]*(1-a)+values[j]*a);s.keyframe_insert('default_value',frame=f)
def key_location(obj,frames,values):
 for f in range(1,frames+1):
  q=(f-1)*(len(values)-1)/max(1,frames-1);i=min(len(values)-1,int(q));j=min(i+1,len(values)-1);a=q-i
  obj.location=[x*(1-a)+y*a for x,y in zip(values[i],values[j])];obj.keyframe_insert('location',frame=f)
def build(name,scene,frames):
 d=load(name);hdri(scene,.45)
 steel=brushed_metal();dark=material('实验台',(.045,.055,.065),.05,.45,0)
 cube('实验台',(0,0,-.05),(2.4,1.8,.1),dark,.015)
 if name=='heat':
  # 温度用伪彩表示；并非金属在该温度下实际发光。
  for i in range(0,101,2):
   x=d['x_m'][i]-.5;m=material('温度标量',(.2,.3,.6),.3,.4,0)
   o=cube('热传导采样单元',(x,0,.12),(.019,.12,.16),m,.002)
   animated_color(o,frames,[(r['temperature_K'][i]-293.15)/80 for r in d['frames']])
  for x in (-.53,.53):cube('恒温端块',(x,0,.12),(.04,.18,.22),steel,.005)
  scene['physics_model']='Fourier heat conduction; false-color temperature, accelerated time, not visible thermal glow.'
 elif name=='electric':
  for x in (-.5,.5):cube('平行金属板',(x,0,.25),(.04,.55,.5),steel,.004)
  blue=material('电场方向示意',(.08,.3,.8),.1,.3,0)
  for i in range(4,37,8):
   for j in range(2,19,4):
    x=d['x_m'][i]*10-.5;y=(j-10)*.025;ex=d['Ex_V_m'][j][i];ey=d['Ey_V_m'][j][i]
    a=Vector((x,y,.25));v=Vector((ex,ey,0)).normalized()
    segment('电场向量',a,a+v*.10,.006,blue)
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.016,radius2=0,depth=.04,location=a+v*.12);o=bpy.context.object;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(blue)
  scene['physics_model']='Electrostatic field vectors, scaled geometry, not visible electromagnetic rays.'
 elif name=='optics':
  glass=material('玻璃',(.95,.98,1),0,.035,0);p=glass.node_tree.nodes.get('Principled BSDF');p.inputs['Transmission'].default_value=1;p.inputs['IOR'].default_value=1.5
  cube('平面玻璃介质',(0,0,.16),(1.25,.8,.32),glass,.008)
  beam=material('光路示意',(.8,.04,.02),0,.35,0)
  # 固定的30度入射示例；直接读取真实计算出的折射角。
  r=next(r for r in d['frames'] if r['theta_i_deg']==30);a=math.radians(30);b=math.radians(r['theta_t_deg']);hit=Vector((0,0,.32))
  segment('入射光路',hit+Vector((-math.sin(a)*.55,0,math.cos(a)*.55)),hit,.006,beam)
  segment('折射光路',hit,hit+Vector((math.sin(b)*.27,0,-math.cos(b)*.27)),.006,beam)
  scene['physics_model']='Snell/Fresnel computed rays at 30 degrees, visible path markers; lossless glass interface.'
 elif name=='fracture':
  # 脆性链的弱连接和断裂后位置由数值模型给出，不冒充实际裂纹扩展。
  rows=d['frames'];brass=material('弹簧链节点',(.65,.35,.09),.8,.28,0)
  for j in range(len(rows[0]['positions_m'])):
   bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.014,location=(0,0,.09))
   o=bpy.context.object;o.name='链节点';o.data.materials.append(brass)
   key_location(o,frames,[(r['positions_m'][j]-.37,0,.09) for r in rows])
  for j in range(12):
   o=cube('弹簧键',(0,0,.09),(.05,.008,.008),steel,0)
   for f in range(1,frames+1):
    idx=round((f-1)*(len(rows)-1)/max(1,frames-1));r=rows[idx];a,b=r['positions_m'][j:j+2]
    o.location=((a+b)/2-.37,0,.09);o.scale.x=(b-a)/.05
    o.hide_render=r['broken_bond']==j;o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f);o.keyframe_insert('hide_render',frame=f)
  scene['physics_model']='Discrete brittle chain, prescribed strength, quasi-static schematic; no continuum crack propagation.'
 elif name=='gas':
  # Sod 流场密度，颜色为数值可视化而不是实际气体外观。
  for i in range(0,400,4):
   x=d['x'][i]-.5;m=material('气体密度伪彩',(.2,.3,.6),0,.45,0)
   o=cube('气体单元',(x,0,.12),(.0098,.17,.17),m,0)
   animated_color(o,frames,[r['density'][i] for r in d['frames']])
  for y in (-.105,.105):cube('激波管边界',(0,y,.12),(1.04,.025,.19),steel,.005)
  scene['physics_model']='Sod 1D Euler shock tube; dimensionless, false-color density, time resampled.'
 else:raise ValueError(name)
 area('主柔光',(1,-2,3),(0,0,.2),120,2);camera(scene,(1.45,-2.1,1.4),(0,0,.20),60,8)
 scene['data_source']=str(ROOT/'tests'/name/'data.json')
