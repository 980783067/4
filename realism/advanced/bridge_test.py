import bpy,sys,importlib.util,pathlib,json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from realism_lib import configure
results=[]
for name in ['taichi_particles','calculix_elastic','openfoam_field']:
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;configure(sc,120,212,2);sc.render.fps=30
 spec=importlib.util.spec_from_file_location('shot',root/'templates'/f'{name}.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.build(sc,3)
 sc.frame_set(1);out=root/'advanced/tests'/name;out.mkdir(exist_ok=True);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
 results.append({'name':name,'status':'scene_build_verified','objects':len(sc.objects),'model':sc.get('physics_model')});print('BRIDGE_OK',name,len(sc.objects),flush=True)
(root/'advanced/tests/bridge-report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
