import os
"""逐句分镜渲染路由：写实主镜头 Cycles，原理演示 Three.js，精确对齐配音。"""
import pathlib,sys,math,subprocess,json,shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
BLENDER=pathlib.Path(os.environ.get('BLENDER_BIN',str(pathlib.Path.home()/'Applications/Blender.app/Contents/MacOS/Blender')))
def run(cmd):
 print('[渲染]',str(cmd[0]),flush=True)
 subprocess.run(list(map(str,cmd)),cwd=ROOT,check=True)
def seconds(path):
 return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(path)],text=True))
def render(job,jobfile,work,w,h,smoke=False,motion_preview=False):
 shots=job.get('shots')
 if not isinstance(shots,list) or len(shots)!=len(job['sentences']):raise ValueError('shots 必须与逐句文案一一对应')
 dest=work/'frames';dest.mkdir(exist_ok=True)
 # 每个镜头采用独立目录，保留 Blender 工程。测试用低清关键帧，正式默认逐帧。
 parts=[];timing=[];cursor=0;prev=0
 for i,shot in enumerate(shots):
  d=seconds(work/f'voice_{i:02d}.wav');cursor+=d
  total=math.ceil(cursor*30-1e-8);frames=total-prev;prev=total
  if frames<1:raise ValueError('空镜头')
  backend=shot.get('backend','cycles')
  if shutil.disk_usage(work).free<5*1024**3:raise RuntimeError('剩余空间低于5GB，停止渲染，保留工程')
  sd=dest/f'shot-{i:03d}';sd.mkdir(exist_ok=True)
  scene=(jobfile.parent/shot['scene']).resolve()
  if not scene.is_relative_to(ROOT):raise ValueError('场景须位于工作室内')
  if not scene.is_file():raise FileNotFoundError(scene)
  rw,rh=(270,480) if (smoke or motion_preview) else (w,h)
  actual=frames
  if backend in ('cycles','eevee'):
   if not BLENDER.is_file():raise RuntimeError('Blender 未安装')
   samples=8 if smoke else 4 if motion_preview else 128 if backend=='cycles' else int(shot.get('samples',32))
   rate=12 if motion_preview else 30
   actual=math.ceil(frames*rate/30)
   # 预览只渲染首帧，不冒充物理动画；正式渲染原生 30fps。
   cmd=[BLENDER,'-b','-t','2','--python-exit-code','1','--python',ROOT/'realism/render_blender.py','--','--scene',scene,'--out',sd,'--width',rw,'--height',rh,'--frames',actual,'--fps',rate,'--samples',samples,'--engine','CYCLES' if backend=='cycles' else 'BLENDER_EEVEE','--physics-cache',work/'physics'/f'shot-{i:03d}']
   if smoke:cmd+=['--single'];actual=1
   if not (smoke or motion_preview) and backend=='cycles':
    from realism.render_v32.manager import render_frames,digest
    spec=dict(scene_sha256=digest(scene),width=rw,height=rh,frames=actual,fps=rate,samples=samples)
    sp=sd/'build-spec.json'
    if sp.exists() and json.loads(sp.read_text())!=spec:raise RuntimeError('分镜配置变化')
    if not (sd/'scene.blend').exists() or not sp.exists():
     if (sd/'queue.json').exists():raise RuntimeError('分镜检查点缺少场景')
     run(['/usr/bin/nice','-n','19',*cmd,'--build-only']);sp.write_text(json.dumps(spec))
    render_frames(sd/'scene.blend',sd,rw,rh,actual,rate,samples)
   else:run(cmd)
   if smoke:
    inp=['-loop','1','-i',sd/'frame-0001.png']
    vf=f"scale={w}:{h},zoompan=z='1+0.0004*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={w}x{h}:fps=30"
   else:inp=['-framerate',str(rate),'-start_number','1','-i',sd/'frame-%04d.png'];vf=f'scale={w}:{h},fps=30,tpad=stop_mode=clone:stop_duration=1' if motion_preview else 'null'
  elif backend=='three':
   rate=4 if smoke else 12 if motion_preview else 30
   actual=math.ceil(frames*rate/30)
   run(['node',ROOT/'render.mjs',sd,scene,rw,rh,actual,rate])
   inp=['-framerate',str(rate),'-i',sd/'frame-%06d.jpg'];vf=f'scale={w}:{h},fps=30,tpad=stop_mode=clone:stop_duration=1'
  else:raise ValueError('未知渲染引擎：'+backend)
  part=work/f'shot-{i:03d}.mp4'
  run(['ffmpeg','-y','-v','error',*inp,'-vf',vf,'-frames:v',str(frames),'-an','-r','30','-c:v','libx264','-preset','veryfast' if (smoke or motion_preview) else 'slow','-crf','23' if (smoke or motion_preview) else '16','-pix_fmt','yuv420p','-threads','2',part])
  parts.append(part)
  if backend in ('cycles','eevee'):
   import hashlib
   if not smoke and actual>1:
    images=sorted(sd.glob('frame-*.png'))
    if len(images)!=actual or len({hashlib.sha256(p.read_bytes()).hexdigest() for p in images})<2:raise RuntimeError('逐帧输出数量或画面变化异常')
   shutil.copy2(sd/'scene.blend',work/f'shot-{i:03d}.blend')
  timing.append(dict(shot=i,backend=backend,video_frames=frames,rendered_frames=actual,preview=smoke or motion_preview,source_fps=rate,still_preview=smoke,physics_report=str(work/'physics'/f'shot-{i:03d}'/'simulation-report.json') if (work/'physics'/f'shot-{i:03d}'/'simulation-report.json').is_file() else None))
  # 已验证编码完成后逐镜清理中间帧，保留成片素材与 .blend。
  if abs(seconds(part)-frames/30)>.1:raise RuntimeError('镜头时长异常')
  # 正式镜头保留检查点，预览清理。
  if smoke or motion_preview:shutil.rmtree(sd)
 f=work/'shot-list.txt';f.write_text(''.join("file '"+str(p)+"'\n" for p in parts))
 out=work/'visual.mp4';run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',f,'-c','copy',out])
 (work/'render-report.json').write_text(json.dumps(timing,indent=2,ensure_ascii=False))
 return out,timing
