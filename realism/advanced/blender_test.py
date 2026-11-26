import bpy,sys,pathlib,importlib.util,json
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from realism_lib import configure
name=sys.argv[-1];out=root/'advanced/tests'/name;out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;configure(sc,180,320,4);sc.render.fps=30
frames=45 if name=='soft' else 1
spec=importlib.util.spec_from_file_location('shot',root/'templates'/f'{name}_lab.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.build(sc,frames);sc.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
if hasattr(m,'prepare'):m.prepare(sc,frames,out/'cache')
rows=m.measure(sc,frames)
if name=='soft':
 assert rows[-1][1]<rows[0][1]-.05 and abs(rows[-1][2]-rows[0][2])<.08,rows
else:assert rows[0][1]==96 and rows[0][2]==72,rows
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
(out/'report.json').write_text(json.dumps({'status':'verified','samples':rows,'model':sc.get('physics_model')},ensure_ascii=False,indent=2));print('VERIFIED',name,rows,flush=True)
