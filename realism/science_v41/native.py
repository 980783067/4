"""实际Blender物理烘焙；冻结求解后的采样网格，避免跨进程读取缓存不一致。"""
import bpy,sys,json,importlib.util,pathlib,math
from mathutils import Matrix
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from realism_lib import configure
name,n,folder=sys.argv[sys.argv.index('--')+1:];n=int(n);d=pathlib.Path(folder)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;configure(sc,180,320,2);sc.render.fps=30;sc.frame_start=1;sc.frame_end=n
spec=importlib.util.spec_from_file_location('model',ROOT/'templates'/f'{name}_lab.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.build(sc,n)
sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(d/'baked.blend'))
if hasattr(m,'prepare'):
 (d/'cache').mkdir();m.prepare(sc,n,d/'cache')
rows=m.measure(sc,n)
if name=='rigid':
 low=rows[28][1][0]-rows[0][1][0];high=rows[28][2][0]-rows[0][2][0];z=[r[3][2] for r in rows]
 i=next(i for i in range(1,len(z)-1) if z[i]<z[i-1] and z[i]<z[i+1]);bounce=max(z[i:i+16])-z[i]
 assert low>high+.12 and bounce>.05
 check={'low_friction_dx':low,'high_friction_dx':high,'rebound_m':bounce}
elif name=='cloth':
 span=rows[-1][2]-rows[-1][1];assert span>.1;check={'final_z_span_m':span}
elif name=='liquid':
 assert max(r[1] for r in rows)>8 and len(set(r[1] for r in rows))>1;check={'mesh_vertices':rows}
elif name=='soft':
 assert rows[-1][1]<rows[0][1]-.05 and abs(rows[-1][2]-rows[0][2])<.08;check={'samples':rows}
else:
 assert rows[0][1:]==[96,72];check={'vertices':96,'faces':72}
names={'rigid':['滑块0','滑块1','碰撞钢球'],'cloth':['织物样品'],'liquid':['液体域'],'soft':['弹性薄片'],'geometry':[]}[name]
# 采样求解网格，独立渲染时不再重新计算物理。低内存限制，最多16组。
samples=sorted(set(round(1+(n-1)*i/min(15,n-1)) for i in range(min(15,n-1)+1))) if n>1 else [1]
model=sc.get('physics_model','')
for idx,f in enumerate(samples):
 sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 for nm in names:
  obj=bpy.data.objects[nm];ev=obj.evaluated_get(dg)
  mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
  assert len(mesh.vertices)>0
  copy=bpy.data.objects.new(f'{nm} solver sample {f}',mesh);sc.collection.objects.link(copy);copy.matrix_world=ev.matrix_world.copy()
  copy.hide_render=True;copy.keyframe_insert('hide_render',frame=0)
  copy.hide_render=False;copy.keyframe_insert('hide_render',frame=idx+1)
  copy.hide_render=True;copy.keyframe_insert('hide_render',frame=idx+2)
  for c in copy.animation_data.action.fcurves:
   for key in c.keyframe_points:key.interpolation='CONSTANT'
for nm in names:bpy.data.objects[nm].hide_render=True
sc.frame_start=1;sc.frame_end=len(samples);sc.frame_set(1)
# 几何采样是可视化而非逐帧连续物理；源采样时刻另存。
sc['v41_sampling']='solver mesh snapshots; held between samples; time remapped for display'
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(d/'scene.blend'))
(d/'native-report.json').write_text(json.dumps(dict(model=model,checks=check,source_frames=len(samples),simulation_frames=n,simulation_fps=30,sampled_frames=samples,display='sampled solver geometry; no interpolated physics'),ensure_ascii=False,indent=2))
