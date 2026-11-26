# V3.0: 求解器数据驱动 Cycles，所有示意映射均明确标记
import bpy, sys, json, math
import numpy as np
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[sys.argv.index('--')+1]); cfg=json.loads(p.read_text())
d=Path(cfg['manifest']).parent; j=json.loads(Path(cfg['manifest']).read_text())
out=Path(cfg['output']);out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=cfg['samples'];s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=cfg['samples']<128
s.render.threads_mode='FIXED';s.render.threads=2;s.render.resolution_x=cfg['width'];s.render.resolution_y=cfg['height'];s.render.resolution_percentage=100
s.render.fps=cfg['fps'];s.frame_start=1;s.frame_end=cfg['frames'];s.render.image_settings.file_format='PNG'
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.08,.1,.15,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.3
s.view_settings.view_transform='Filmic'
def mat(n,c,metal=0,emit=0):
 m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=.28;b.inputs['Emission'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit;return m
def cube(n,loc,scale,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(m);return o
def sphere(n,loc,r,m):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=loc);o=bpy.context.object;o.name=n;o.data.materials.append(m);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,loc,power,color):
 a=bpy.data.lights.new(n,'AREA');a.energy=power;a.color=color;a.shape='DISK';a.size=4;o=bpy.data.objects.new(n,a);s.collection.objects.link(o);o.location=loc;aim(o,(0,0,0));return o
def label(txt,loc,size=.24):
 a=bpy.data.curves.new(txt,'FONT');a.body=txt;a.align_x='CENTER';a.size=size;o=bpy.data.objects.new(txt,a);s.collection.objects.link(o);o.location=loc;o.data.materials.append(white);return o
def color(v):return (.03+.8*v,.12+.45*(1-abs(2*v-1)),.85*(1-v)+.04)
def interp_linear(o):
 if o.animation_data and o.animation_data.action:
  for f in o.animation_data.action.fcurves:
   for k in f.keyframe_points:k.interpolation='LINEAR'
base=mat('Graphite',(.045,.065,.09),.45);white=mat('White',(.8,.9,1),0,.5);blue=mat('Data blue',(.04,.45,.8),.2,.2)
cube('Studio floor',(0,0,-1.35),(12,12,.2),base)
light('Key',(1,-4,6),850,(1,.89,.75));light('Fill',(-4,2,4),650,(.48,.72,1))
cam=bpy.data.cameras.new('Camera');o=bpy.data.objects.new('Camera',cam);s.collection.objects.link(o);o.location=(6,-9,7);aim(o,(0,0,.25));cam.type='ORTHO';cam.ortho_scale=7.5 if cfg['width']>=cfg['height'] else 8.8;s.camera=o
header=label(j['engine'].upper()+' | SOLVER DATA',(0,0,2.65),.25);header.rotation_euler=o.rotation_euler
mode=j['kind'];report={'engine':j['engine'],'kind':mode,'mapping':None,'samples':[]}
def frame_at(i,n):return 1+(s.frame_end-1)*i/max(1,n-1)
if mode=='curve':
 x=np.array(j['x']);y=np.array(j['y']);lo=0 if j['engine']=='ngspice' else float(y.min());hi=max(float(y.max()),lo+1e-12);n=min(len(y),90)
 body=cube('Scalar display (not physical deformation)',(0,0,0),(2.3,1.65,.15),base)
 bar=cube('Value column',(0,0,-1.15),(.75,.75,.01),blue)
 b=blue.node_tree.nodes.get('Principled BSDF')
 lamp=light('Data display illumination',(0,-2,2),0,(.12,.65,1))
 for i,t in enumerate(np.linspace(x[0],x[-1],n)):
  v=float(np.interp(t,x,y));q=float(np.clip((v-lo)/(hi-lo),0,1));f=frame_at(i,n);h=.03+2.5*q
  bar.scale.z=h;bar.location.z=-1.15+h/2;bar.keyframe_insert('scale',frame=f);bar.keyframe_insert('location',frame=f)
  b.inputs['Emission Strength'].default_value=.1+q*2;b.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
  lamp.data.energy=30+160*q;lamp.data.keyframe_insert('energy',frame=f)
  report['samples'].append([float(t),v,q])
 interp_linear(bar);report['mapping']='scalar display height, emissive indicator and illustrative illumination; not physical displacement or measured light'
 txt=label('SCALAR DISPLAY / '+j['yunit'],(0,0,-.8),.19);txt.rotation_euler=o.rotation_euler
elif mode=='particles':
 a=np.load(d/j['file']);assert a.ndim==3 and a.shape[2]==3
 center=(a.min(axis=(0,1))+a.max(axis=(0,1)))/2;scale=3.5/max(float(np.ptp(a,axis=(0,1)).max()),1e-12)
 for k in range(a.shape[1]):
  obj=sphere('Particle %03d'%k,(0,0,0),.12,blue)
  for i,pts in enumerate(a):
   obj.location=tuple((pts[k]-center)*scale+np.array([0,0,.8]));obj.keyframe_insert('location',frame=frame_at(i,len(a)))
  interp_linear(obj)
 report['mapping']='particle coordinates, uniform display scale; '+('periodic jumps are not corrected' if j['engine']=='lammps' else 'point markers, not physical particle diameter');report['samples']=[{'index':i,'particle_0':v[0].tolist()} for i,v in enumerate(a)]
elif mode=='field':
 a=np.load(d/j['file']);assert a.ndim==3
 ix=np.linspace(0,a.shape[1]-1,min(32,a.shape[1])).round().astype(int);iy=np.linspace(0,a.shape[2]-1,min(32,a.shape[2])).round().astype(int);a=a[:,ix][:,:,iy];nx,ny=a.shape[1:];assert nx>=2 and ny>=2;vmax=max(float(abs(a).max()),1e-20)
 verts=[((i/(nx-1)-.5)*4,(k/(ny-1)-.5)*2,0) for i in range(nx) for k in range(ny)]
 faces=[(i*ny+k,(i+1)*ny+k,(i+1)*ny+k+1,i*ny+k+1) for i in range(nx-1) for k in range(ny-1)]
 mesh=bpy.data.meshes.new('Field surface');mesh.from_pydata(verts,[],faces);mesh.update();obj=bpy.data.objects.new('Signed field display (not deformation)',mesh);s.collection.objects.link(obj);obj.data.materials.append(blue);obj.shape_key_add(name='Basis')
 for i,z in enumerate(a):
  key=obj.shape_key_add(name='Field_%03d'%i)
  for k,v in enumerate(z.flatten()):key.data[k].co.z=float(v/vmax)*.8
  f=frame_at(i,len(a));key.value=1;key.keyframe_insert('value',frame=f)
  if i>0:key.value=0;key.keyframe_insert('value',frame=frame_at(i-1,len(a)))
  if i<len(a)-1:key.value=0;key.keyframe_insert('value',frame=frame_at(i+1,len(a)))
 interp_linear(mesh.shape_keys);report['mapping']='normalized field height: '+j.get('field_label','Ez')+'; not physical surface deformation or visible light';report['samples']=[float(np.max(abs(z))) for z in a];txt=label(j.get('field_label','NORMALIZED Ez'),(0,0,-.8),.19);txt.rotation_euler=o.rotation_euler
elif mode=='displacement':
 a=np.load(d/j['file']);xyz=a['coords'];delta=a['displacement'];faces=a['faces'];scale=12
 verts=[((q[0]-.15)*scale,0,(q[1]-.02)*scale+.6) for q in xyz]
 mesh=bpy.data.meshes.new('FEM mesh');mesh.from_pydata(verts,[],faces.tolist());mesh.update();obj=bpy.data.objects.new('Aluminium cantilever FEM',mesh);s.collection.objects.link(obj);obj.data.materials.append(mat('Aluminium',(.65,.68,.73),.8))
 obj.shape_key_add(name='Unloaded');key=obj.shape_key_add(name='Full load')
 factor=float(j.get('display_displacement_factor',1))
 for k,q in enumerate(delta):
  key.data[k].co.x+=float(q[0])*scale*factor;key.data[k].co.z+=float(q[1])*scale*factor
 key.value=0;key.keyframe_insert('value',frame=1);key.value=1;key.keyframe_insert('value',frame=s.frame_end);interp_linear(mesh.shape_keys)
 cube('Fixed support',(-1.9,0,.6),(.2,.8,.8),base)
 mod=obj.modifiers.new('Illustrative thickness','SOLIDIFY');mod.thickness=.18
 txt=label('QUASI-STATIC LOAD / DEFLECTION x'+str(factor),(0,0,-.8),.19);txt.rotation_euler=o.rotation_euler
 report['mapping']='FEM nodal displacement mapped to mesh shape key; linear elastic quasi-static load ramp; displacement magnification '+str(factor)
 report['samples']=[0,float(np.max(np.linalg.norm(delta,axis=1)))]
else:
 a=np.load(d/j['file']);assert a.ndim==2 and a.shape[1]>=4
 xyz=a[:,:3];center=(xyz.min(0)+xyz.max(0))/2;scale=3.7/max(float(np.ptp(xyz,axis=0).max()),1e-12);lo=float(a[:,-1].min());hi=float(a[:,-1].max());palette=[mat('Field bin %d'%i,color(i/31)) for i in range(32)]
 for k,v in enumerate(a):
  q=float(np.clip((v[-1]-lo)/max(hi-lo,1e-20),0,1));pos=(xyz[k]-center)*scale;pos[2]+=.15;sphere('Node %d'%k,pos,.065,palette[round(q*31)])
 report['mapping']='static solver node positions and scalar false color; no time evolution';report['samples']=[lo,hi,len(a)]
s['science_engine']=j['engine'];s['science_mapping']=report['mapping'];s['source_manifest']=cfg['manifest'];s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
(out/'mapping.json').write_text(json.dumps(report,indent=2))
if not cfg.get('build_only'):
 s.render.filepath=str(out/'frame-');bpy.ops.render.render(animation=True)

