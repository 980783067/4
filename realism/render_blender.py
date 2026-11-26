# Blender 后台入口，逐帧/单帧均可，输出可编辑 .blend。
import sys,pathlib,argparse,importlib.util,bpy
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from realism_lib import configure
p=argparse.ArgumentParser();p.add_argument('--scene',required=True);p.add_argument('--out',required=True);p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True);p.add_argument('--frames',type=int,required=True);p.add_argument('--samples',type=int,default=128);p.add_argument('--single',action='store_true');p.add_argument('--build-only',action='store_true');p.add_argument('--engine',default='CYCLES',choices=['CYCLES','BLENDER_EEVEE']);p.add_argument('--exr',action='store_true');p.add_argument('--fps',type=int,default=30);p.add_argument('--physics-cache',default='')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
spec=importlib.util.spec_from_file_location('shot_scene',a.scene);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
configure(sc,a.width,a.height,a.samples,a.engine,not a.single);sc.render.fps=a.fps;
if a.engine=='CYCLES' and a.samples>=128:sc.cycles.use_adaptive_sampling=False
sc.frame_start=1;sc.frame_end=a.frames;mod.build(sc,a.frames);sc.frame_set(1)
sc.render.filepath=str(out/'frame-')
if hasattr(mod,'prepare'):
 import json
 cache=pathlib.Path(a.physics_cache or str(out/'physics-cache')).resolve();cache.mkdir(parents=True,exist_ok=True)
 # 先保存工程，保证流体求解器可写磁盘缓存。
 bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
 mod.prepare(sc,a.frames,cache)
 rows=mod.measure(sc,a.frames) if hasattr(mod,'measure') else []
 if a.frames>1 and rows and len({json.dumps(x[1:]) for x in rows})<2:raise RuntimeError('物理采样没有状态变化')
 (cache/'simulation-report.json').write_text(json.dumps({'model':sc.get('physics_model','unspecified'),'frames':a.frames,'fps':a.fps,'samples':rows},ensure_ascii=False,indent=2))
sc.frame_set(1);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
if a.build_only:
 # 未烘焙的物理模拟不能跨进程独立跳帧。
 if any(m.type in {'CLOTH','SOFT_BODY','FLUID','DYNAMIC_PAINT','PARTICLE_SYSTEM'} for o in sc.objects for m in o.modifiers) or sc.rigidbody_world:
  if not hasattr(mod,'prepare'):raise RuntimeError('含物理模拟的镜头必须先烘焙并验证缓存')
 pass
elif a.single:
 sc.render.filepath=str(out/'frame-0001.png');bpy.ops.render.render(write_still=True)
 if a.exr:
  sc.render.image_settings.file_format='OPEN_EXR';sc.render.filepath=str(out/'frame-0001.exr');bpy.ops.render.render(write_still=True)
else:bpy.ops.render.render(animation=True)
