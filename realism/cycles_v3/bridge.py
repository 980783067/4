# V3.0 后端：保留旧求解接口，禁止失败后静默降级
from pathlib import Path
import json,subprocess,math,shutil,hashlib,os
ROOT=Path(__file__).resolve().parent
BLENDER=Path(os.environ.get('BLENDER_BIN',str(Path.home()/'Applications/Blender.app/Contents/MacOS/Blender')))
def render(manifest,out,w,h,frames,preview=False,smoke=False):
 out=Path(out);d=out.parent/'cycles-v3';d.mkdir(exist_ok=True)
 if shutil.disk_usage(d).free<5*1024**3:raise RuntimeError('剩余空间不足5GB')
 rate=2 if smoke else 6 if preview else 30
 actual=max(2,math.ceil(frames*rate/30)) if (smoke or preview) else frames
 rw,rh=(180,320) if smoke else (270,480) if preview else (w,h)
 if not (smoke or preview) and (w,h,rate,actual)!=(1080,1920,30,frames):raise ValueError('正式科学渲染必须原生1080x1920、30FPS')
 cfg=dict(manifest=str(Path(manifest).resolve()),output=str(d),width=rw,height=rh,fps=rate,frames=actual,samples=2 if smoke else 4 if preview else 128,build_only=True)
 from realism.render_v32.manager import render_frames,digest
 cfg['manifest_sha256']=digest(manifest)
 cfg['scene_script_sha256']=digest(ROOT/'scene.py')
 cp=d/'config.json'
 if cp.exists() and json.loads(cp.read_text())!=cfg:raise RuntimeError('科学场景配置变化，禁止混用旧帧')
 cp.write_text(json.dumps(cfg))
 if not (d/'scene.blend').exists() or not (d/'mapping.json').exists():
  if (d/'queue.json').exists():raise RuntimeError('检查点缺少原场景，禁止覆盖')
  with (d/'cycles.log').open('a') as log:
   subprocess.run(['/usr/bin/nice','-n','19',str(BLENDER),'-b','-t','1','--python-exit-code','1','--python',str(ROOT/'scene.py'),'--',str(cp)],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=900)
 from realism.auto_camera.unified import prepare as direct_camera
 directed,camera_report=direct_camera(d/'scene.blend',d,manifest)
 state=render_frames(directed,d,rw,rh,actual,rate,cfg['samples'],preview or smoke)
 if state['status']!='verified':raise RuntimeError('渲染尚未完成')
 images=sorted(d.glob('frame-*.png'));assert len(images)==actual
 mapping=json.loads((d/'mapping.json').read_text())
 hashes={hashlib.sha256(f.read_bytes()).hexdigest() for f in images}
 if mapping['kind']!='points' and actual>1:assert len(hashes)>1
 from PIL import Image
 for f in images:
  with Image.open(f) as im:
   if im.size!=(rw,rh):raise RuntimeError('原始渲染帧尺寸异常')
 vf=['-vf',f'scale={w}:{h},fps=30,tpad=stop_mode=clone:stop_duration=1'] if (smoke or preview) else []
 subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(rate),'-start_number','1','-i',str(d/'frame-%04d.png'),*vf,'-frames:v',str(frames),'-an','-c:v','libx264','-preset','slow' if not (smoke or preview) else 'veryfast','-crf','16' if not (smoke or preview) else '23','-threads','2','-pix_fmt','yuv420p',str(out)],check=True)
 v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames','-of','json',str(out)]))['streams'][0]
 if (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))!=(w,h,'30/1',frames):raise RuntimeError('视频编码尺寸、帧率或帧数异常')
 report=dict(engine=mapping['engine'],backend='Blender Cycles CPU',mapping=mapping['mapping'],source_fps=rate,source_resolution=f'{rw}x{rh}',samples=cfg['samples'],native_render=not (smoke or preview),rendered_frames=actual,distinct_frames=len(hashes),preview=preview or smoke,scene=str(d/'scene.blend'),manifest_sha256=hashlib.sha256(Path(manifest).read_bytes()).hexdigest())
 report['camera_unified']=camera_report
 (d/'report.json').write_text(json.dumps(report,indent=2))
 # 保留帧直到成片通过验收；可由显式清理命令释放。
 return report


def prepare_elastic(work):
 from realism.science_engines.video_adapter import run
 d=Path(work)/'fenicsx-elastic';d.mkdir(parents=True,exist_ok=False)
 p=ROOT.parent/'science_engines/envs/fenicsx'
 run([p/'bin/python',ROOT/'elastic.py'],d,p)
 checks=json.loads((d/'solver.log').read_text().splitlines()[-1])
 j=dict(engine='fenicsx',kind='displacement',file='beam.npz',model='Plane stress aluminium cantilever; quasi-static body force ramp',display_displacement_factor=300,checks=checks,artifacts={'beam.npz':hashlib.sha256((d/'beam.npz').read_bytes()).hexdigest()})
 m=d/'manifest.json';m.write_text(json.dumps(j,indent=2));return m
