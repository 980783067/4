# V3.2 逐帧恢复管理器（只控制本系统 Blender 子进程）
import argparse,fcntl,hashlib,json,os,re,shutil,signal,subprocess,time
from pathlib import Path
from PIL import Image
BLENDER=Path(os.environ.get('BLENDER_BIN',str(Path.home()/'Applications/Blender.app/Contents/MacOS/Blender')))
LOCK=Path.home()/'.cache/concat-render-v32.lock'
GIB=1024**3
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
 return h.hexdigest()
def atomic(p,obj):
 p=Path(p);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2));os.replace(tmp,p)
def valid(p,size,sha=None):
 try:
  with Image.open(p) as im:
   if im.format!='PNG' or im.size!=size:return False
   im.verify()
  with Image.open(p) as im:im.load()
  return not sha or digest(p)==sha
 except Exception:return False
def resources(d):
 try:
  m=subprocess.check_output(['/usr/bin/memory_pressure','-Q'],text=True,timeout=8)
  mem=int(re.search(r'free percentage: (\d+)%',m).group(1))
 except Exception:mem=None
 try:
  rows=subprocess.check_output(['ps','-axo','pid=,pcpu=,comm='],text=True,timeout=5).splitlines()
  mt=[r.strip().split(None,2) for r in rows if re.search(r'terminal64|metatrader|wine64|wineserver|mt5',r,re.I)]
  cpu=sum(float(r[1]) for r in mt)
 except Exception:mt=[];cpu=None
 free=shutil.disk_usage(d).free
 return dict(free_bytes=free,memory_free_pct=mem,mt5_cpu_pct=cpu,mt5_processes=len(mt))
def blocked(r):
 return r['free_bytes']<5*GIB or r['memory_free_pct'] is None or r['memory_free_pct']<15 or r['mt5_cpu_pct'] is None or r['mt5_cpu_pct']>40
def wait_resources(d,state,save):
 while True:
  r=resources(d);state['resources']=r
  if not blocked(r):return r
  state['status']='waiting_resources';save();time.sleep(15)
def render_frames(scene,d,width,height,frames,fps,samples,preview=False,limit=None,engine='CYCLES',source_frames=None,source_map=None):
 scene=Path(scene).resolve();d=Path(d).resolve();d.mkdir(parents=True,exist_ok=True)
 if not preview and (width,height,fps,samples,engine)!=(1080,1920,30,128,'CYCLES'):raise ValueError('正式渲染要求1080x1920/30FPS/128采样/Cycles')
 spec=dict(scene_sha256=digest(scene),width=width,height=height,frames=frames,fps=fps,samples=samples,engine=engine,preview=preview)
 if source_frames is not None:
  if not isinstance(source_frames,int) or source_frames<1:raise ValueError('无效源帧数量')
  spec['source_frames']=source_frames
 if source_map is not None:
  if len(source_map)!=frames or any(type(x)!=int or not 1<=x<=(source_frames or frames) for x in source_map) or source_map!=sorted(source_map):raise ValueError('无效变速映射')
  spec['source_map']=source_map
 statefile=d/'queue.json';state=json.loads(statefile.read_text()) if statefile.exists() else dict(spec=spec,done={},attempts={},status='queued')
 if state['spec']!=spec:raise RuntimeError('场景或参数改变，禁止混用旧帧')
 def save():state['updated']=time.strftime('%Y-%m-%d %H:%M:%S');atomic(statefile,state)
 LOCK.parent.mkdir(parents=True,exist_ok=True)
 with LOCK.open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  if statefile.exists():
   state=json.loads(statefile.read_text())
   if state['spec']!=spec:raise RuntimeError('检查点配置变化')
  completed=0;state['status']='running';save()
  try:
   for n in range(1,frames+1):
    k=str(n);f=d/('frame-%04d.png'%n);tmp=d/('.frame-%04d.partial.png'%n)
    if k in state['done'] and valid(f,(width,height),state['done'][k]):continue
    state['done'].pop(k,None)
    if f.exists():f.unlink()
    if limit is not None and completed>=limit:state['status']='checkpoint';save();return state
    for attempt in range(1,4):
     wait_resources(d,state,save)
     state['status']='rendering';state['current_frame']=n;state['attempts'][k]=state['attempts'].get(k,0)+1;save()
     tmp.unlink(missing_ok=True)
     # 固定真实渲染参数；不改变仿真缓存及原场景内容。
     source_n=source_map[n-1] if source_map is not None else n if source_frames is None else 1+round((source_frames-1)*(n-1)/max(1,frames-1))
     expr=f"import bpy; s=bpy.context.scene; s.render.engine={engine!r}; s.render.resolution_x={width}; s.render.resolution_y={height}; s.render.resolution_percentage=100; s.render.fps={fps}; s.render.fps_base=1; s.render.threads_mode='FIXED'; s.render.threads=1; s.render.image_settings.file_format='PNG'; s.cycles.samples={samples}; s.cycles.use_adaptive_sampling={preview!r}; s.frame_set({source_n}); markers=[m for m in s.timeline_markers if m.camera and m.frame<={source_n}]; s.camera=max(markers,key=lambda m:m.frame).camera if markers else s.camera; s.view_settings.exposure=float(s.camera.get('v2_exposure',s.view_settings.exposure)); s.render.filepath={str(tmp)!r}; bpy.ops.render.render(write_still=True)"
     with (d/'worker.log').open('a') as log:
      print('FRAME',n,'ATTEMPT',attempt,flush=True,file=log)
      proc=subprocess.Popen(['/usr/bin/nice','-n','19',str(BLENDER),'-b',str(scene),'-t','1','--python-exit-code','1','--python-expr',expr],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
      paused=False
      try:
       while proc.poll() is None:
        r=resources(d);state['resources']=r
        if r['free_bytes']<5*GIB or (r['memory_free_pct'] is not None and r['memory_free_pct']<8):
         if paused:os.killpg(proc.pid,signal.SIGCONT);paused=False
         os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=20);break
        want=blocked(r)
        if want!=paused:
         try:os.killpg(proc.pid,signal.SIGSTOP if want else signal.SIGCONT);paused=want
         except ProcessLookupError:break
        state['status']='paused_resources' if paused else 'rendering';save()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:pass
      finally:
       if proc.poll() is None:
        if paused:os.killpg(proc.pid,signal.SIGCONT)
        os.killpg(proc.pid,signal.SIGKILL);proc.wait()
     if proc.returncode==0 and valid(tmp,(width,height)):
      os.replace(tmp,f);state['done'][k]=digest(f);completed+=1;save();break
     tmp.unlink(missing_ok=True)
     if attempt==3:raise RuntimeError(f'第{n}帧连续失败3次，保留检查点')
   state['status']='verified';state.pop('current_frame',None);save();return state
  except BaseException as e:
   state['status']='interrupted';state['error']=str(e);save();raise
def main():
 p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('--status',action='store_true');p.add_argument('--limit',type=int);a=p.parse_args()
 d=Path(a.directory);q=json.loads((d/'queue.json').read_text())
 if a.status:print(json.dumps(q,ensure_ascii=False,indent=2));return
 s=q['spec'];render_frames(d/'scene.blend',d,s['width'],s['height'],s['frames'],s['fps'],s['samples'],s['preview'],a.limit,s['engine'],s.get('source_frames'),s.get('source_map'))
if __name__=='__main__':main()

