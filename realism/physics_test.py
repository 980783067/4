import bpy,sys,pathlib,importlib.util,json,traceback
root=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(root))
from realism_lib import configure
name=sys.argv[-1];out=root/'physics-tests'/name;out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
configure(sc,180,320,4);sc.render.fps=30
frames=75 if name!='liquid' else 20
spec=importlib.util.spec_from_file_location('shot',root/'templates'/f'{name}_lab.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.build(sc,frames);sc.frame_set(1)
# Mantaflow requires a saved project before bake; permanent cache directory.
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
m.prepare(sc,frames,out/'cache')
rows=m.measure(sc,frames)
if name=='rigid':
 # 正常下坡滑块移动距离应大于高摩擦滑块；球先下降后回弹。
 low=rows[28][1][0]-rows[0][1][0];high=rows[28][2][0]-rows[0][2][0]
 z=[r[3][2] for r in rows];i=next(i for i in range(1,len(z)-1) if z[i]<z[i-1] and z[i]<z[i+1]);bounce=max(z[i:i+16])-z[i]
 v1=(rows[44][1][0]-rows[40][1][0])*30/4;v2=(rows[48][1][0]-rows[44][1][0])*30/4
 metrics={'low_friction_dx_m':low,'high_friction_dx_m':high,'rebound_m':bounce,'inertia_velocity_1_m_s':v1,'inertia_velocity_2_m_s':v2}
 # 以第一段碰撞后速度变化为验证，而不是要求等于真实钢球参数。
 assert low>high+.12 and bounce>.05 and v1>0 and abs(v2-v1)/v1<.2,metrics
elif name=='cloth':
 metrics={'initial_z_span_m':rows[0][2]-rows[0][1],'final_z_span_m':rows[-1][2]-rows[-1][1]}
 assert metrics['final_z_span_m']>.10,metrics
else:
 metrics={'mesh_vertices':rows,'cache_files':len(list((out/'cache').rglob('*')))}
 assert max(r[1] for r in rows)>8 and len(set(r[1] for r in rows))>1,metrics
sc.frame_set(1);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
(out/'report.json').write_text(json.dumps({'status':'verified','metrics':metrics,'samples':rows},ensure_ascii=False,indent=2))
print('PHYSICS_OK',name,metrics,flush=True)
