"""V4.1：独立工况、新鲜数据、数值检查、明确显示语义。"""
from pathlib import Path
import os,sys,shutil,subprocess,json,math,re
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
A=ROOT/'realism/advanced'
from realism.science_engines.video_adapter import run
from realism.render_v32.manager import digest,atomic
CAT={
 'calculix':('calculix','一米钢立方体单轴拉伸，E=210GPa、泊松比0、1MPa应力；准静态位移标量，不是动态拉伸。'),
 'openfoam':('openfoam','icoFoam v2406二维顶盖驱动方腔，20×20×1网格，0.5秒；速度大小假彩/高度示意，不是液面。'),
 'taichi':('taichi','256个无阻力自由落体计算点，重力9.80665m/s²，0.5秒；点符号不是分子或流体。'),
 'fourier':('fourier','一米棒固定293.15K两端，初始正弦80K扰动，一维热扩散；标量数据展示。'),
 'electrostatic':('electrostatic','0.1m间距、100V平行板，二维Laplace稳态电势；静态数据。'),
 'biot-savart':('biot-savart','半径0.05m圆环、2A电流，轴向静磁场；静态空间数据。'),
 'snell':('snell','空气入射至折射率1.5无损介质，0至80度角扫描，Fresnel反射率；参数扫描而非时间演化。'),
 'fracture':('fracture','12个离散弹簧串联、一个弱键、准静态加载，非连续体裂纹。'),
 'euler':('euler','一维无量纲Sod激波管，Euler守恒方程有限体积；密度数据示意。'),
 'bullet':('bullet','Blender刚体：22度斜面、不同摩擦系数与球回弹，75帧30Hz基准；数值示例。'),
 'cloth':('cloth','Blender布料落在球面，75帧30Hz基准；质量弹簧近似。'),
 'mantaflow':('mantaflow','Blender液体坠落，24低网格、20帧30Hz；定性基准非高精度实验。'),
 'soft-body':('soft-body','Blender软体固定边薄片重力弯曲，45帧30Hz；质量弹簧近似，不是有限元。'),
 'geometry-nodes':('geometry-nodes','Blender Geometry Nodes生成12片散热鳍片；仅几何生成，不是热传导计算。')
}
NATIVE={'bullet':('rigid',75),'cloth':('cloth',75),'mantaflow':('liquid',20),'soft-body':('soft',45),'geometry-nodes':('geometry',1)}
SELF={'fourier':'heat','electrostatic':'electric','biot-savart':'magnetic','snell':'optics','fracture':'fracture','euler':'gas'}
def finish(d,j):
 j.update(source='fresh execution; fixed benchmark',artifacts={str(f.relative_to(d)):digest(f) for f in d.rglob('*') if f.is_file() and f.name!='manifest.json'})
 m=d/'manifest.json';atomic(m,j);return m
def curve(x,y,xunit,yunit,**kw):
 return dict(kind='curve',x=list(map(float,x)),y=list(map(float,y)),xunit=xunit,xscale=1,yunit=yunit,**kw)
def field(d,a,label,**kw):
 a=np.asarray(a,dtype=float)
 if a.ndim!=3 or not np.isfinite(a).all():raise RuntimeError('场数组无效')
 np.save(d/'field.npy',a)
 return dict(kind='field',file='field.npy',field_label=label,**kw)
def points(d,x,y,z,v,**kw):
 a=np.column_stack((x,y,z,v))
 if not np.isfinite(a).all():raise RuntimeError('点阵无效')
 np.save(d/'points.npy',a)
 return dict(kind='points',file='points.npy',**kw)
def solve(k,d):
 d.mkdir(parents=True,exist_ok=False)
 if k=='calculix':
  shutil.copy2(A/'tests/calculix/bar.inp',d/'bar.inp');p=A/'envs/calculix'
  run([p/'bin/ccx','-i','bar'],d,p)
  s=(d/'bar.dat').read_text();seg=s.split('stresses',1)[0]
  vals=[float(l.split()[1]) for l in seg.splitlines() if re.match(r'^\s+[2367]\s+[-+\d.]',l)]
  ref=1e6/210e9
  if len(vals)!=4 or max(abs(v-ref) for v in vals)>1e-9:raise RuntimeError('CalculiX 位移校验失败')
  j=curve([0,1],[0,np.mean(vals)],'load fraction','m',model='uniaxial displacement versus quasi-static load fraction',checks={'max_abs_error_m':max(abs(v-ref) for v in vals),'displacement_m':float(np.mean(vals))})
 elif k=='taichi':
  shutil.copy2(A/'taichi_test.py',d/'solve.py');(d/'tests').mkdir()
  run([A/'envs/taichi/bin/python','solve.py'],d)
  p=d/'tests/taichi';r=json.loads((p/'report.json').read_text());rows=json.loads((p/'trajectory.json').read_text())
  a=np.array([x['positions'] for x in rows])
  if a.shape!=(7,256,3) or not np.isfinite(a).all():raise RuntimeError('轨迹异常')
  np.save(d/'particles.npy',a)
  j=dict(kind='particles',file='particles.npy',model='gravity trajectory; point markers',checks=r)
 elif k=='openfoam':
  src=A/'openfoam-unpack/OpenFOAM-v2406.app/Contents/Resources/etc/bashrc'
  mounted=Path('/Volumes/OpenFOAM-v2406/etc/bashrc')
  bashrc=os.environ.get('OPENFOAM_BASHRC',str(mounted if mounted.is_file() else src))
  case=d/'tests/openfoam-cavity';case.mkdir(parents=True)
  base=Path(bashrc).parent.parent
  plat=base/'platforms/darwin64ClangDPInt32Opt'
  fixture=base/'tutorials/incompressible/icoFoam/cavity/cavity'
  if plat.is_dir() and fixture.is_dir():
   shutil.copytree(fixture,case,dirs_exist_ok=True)
   env=dict(os.environ,WM_PROJECT_DIR=str(base),WM_PROJECT_VERSION='v2406',FOAM_ETC=str(base/'etc'),FOAM_TUTORIALS=str(base/'tutorials'),FOAM_APPBIN=str(plat/'bin'),FOAM_LIBBIN=str(plat/'lib'),DYLD_LIBRARY_PATH=str(plat/'lib'),OMP_NUM_THREADS='1')
   with (d/'solver.log').open('a') as log:
    for executable in ('blockMesh','icoFoam'):
     subprocess.run(['/usr/bin/nice','-n','10',str(plat/'bin'/executable)],cwd=case,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=40)
  else:
   script='set -e; b="$1"; c="$2"; set --; source "$b"; cd "$c"; cp -R "$FOAM_TUTORIALS/incompressible/icoFoam/cavity/cavity/." .; blockMesh; icoFoam'
   run(['/bin/bash','-c',script,'foam',bashrc,case],d)
  shutil.copy2(A/'openfoam_field.py',d/'parse.py');run([sys.executable,'parse.py'],d)
  r=json.loads((case/'report.json').read_text());data=json.loads((case/'field.json').read_text())
  xy=np.array(data['centres_m']);ix=np.unique(np.round(xy[:,0],9),return_inverse=True)[1];iy=np.unique(np.round(xy[:,1],9),return_inverse=True)[1]
  a=np.zeros((len(data['frames']),20,20))
  for n,row in enumerate(data['frames']):a[n,ix,iy]=np.linalg.norm(row['velocity'],axis=1)
  if r['cells']!=400 or r['saved_fields']!=5 or not .5<r['max_cell_speed_m_s']<1.2:raise RuntimeError('方腔基准范围异常')
  j=field(d,a,'speed magnitude m/s',model='OpenFOAM cavity speed magnitude, field height is illustrative',checks=r)
 elif k in SELF:
  name=SELF[k];s=ROOT/'realism/science'
  shutil.copy2(s/'solve.py',d/'solve.py');(d/'tests').mkdir()
  if name=='magnetic':
   shutil.copy2(s/'magnetic.py',d/'magnetic.py');run([sys.executable,'magnetic.py'],d)
  else:run([sys.executable,'-c','import solve; solve.'+name+'()'],d)
  p=d/'tests'/name;r=json.loads((p/'report.json').read_text());data=json.loads((p/'data.json').read_text())
  common=dict(model=r['model'],checks=r)
  if name=='heat':
   a=np.array([x['temperature_K'] for x in data['frames']])
   j=field(d,np.repeat(a[:,:,None],2,axis=2),'temperature K',**common)
  elif name=='gas':
   a=np.array([x['density'] for x in data['frames']])
   j=field(d,np.repeat(a[:,:,None],2,axis=2),'dimensionless density',**common)
  elif name=='electric':
   x,y=np.meshgrid(data['x_m'],np.array(data['y_m'])*data['dx_m'])
   j=points(d,x.ravel(),y.ravel(),np.zeros(x.size),np.array(data['potential_V']).ravel(),**common)
  elif name=='magnetic':
   z=np.array(data['z_m']);j=points(d,np.zeros(len(z)),np.zeros(len(z)),z,np.array(data['B_T'])[:,2],**common)
  elif name=='optics':
   j=curve([v['theta_i_deg'] for v in data['frames']],[v['R'] for v in data['frames']],'incidence angle deg','reflectance',**common)
  else:
   j=curve([v['displacement_m'] for v in data['frames']],[v['force_N'] for v in data['frames']],'displacement m','force N',**common)
 elif k in NATIVE:
  from realism.render_v32.manager import BLENDER
  name,n=NATIVE[k]
  run([BLENDER,'-b','-t','1','--python-exit-code','1','--python',ROOT/'realism/science_v41/native.py','--',name,str(n),d],d)
  r=json.loads((d/'native-report.json').read_text())
  j=dict(kind='native_scene',file='scene.blend',model=r['model'],checks=r,source_frames=r['source_frames'],static=name=='geometry')
 else:raise ValueError(k)
 j['engine']=CAT[k][0];return finish(d,j)
def render_native(manifest,out,w,h,frames,preview=False,smoke=False):
 from realism.render_v32.manager import render_frames
 j=json.loads(manifest.read_text());out=Path(out);d=out.parent/'native-render';d.mkdir(exist_ok=True)
 rate=2 if smoke else 6 if preview else 30
 n=max(2,math.ceil(frames*rate/30)) if (smoke or preview) else frames
 rw,rh=(180,320) if smoke else (270,480) if preview else (w,h)
 scene=manifest.parent/j['file'];samples=2 if smoke else 4 if preview else 128
 camera_plan=j['checks'].get('camera_v2');mapping=None
 if camera_plan:
  from realism.auto_camera.events import source_map
  if camera_plan['status']!='verified':raise RuntimeError('自主摄影质检不合格')
  if camera_plan.get('vision_required') and camera_plan.get('vision_status')!='verified':raise RuntimeError('V3视觉审查未通过')
  n=max(n,len(camera_plan['shots']))
  mapping=source_map(camera_plan,n)
 from realism.auto_camera.unified import prepare as direct_camera
 scene,camera_report=direct_camera(scene,d,manifest)
 state=render_frames(scene,d,rw,rh,n,rate,samples,preview or smoke,source_frames=j['source_frames'],source_map=mapping)
 if state['status']!='verified':raise RuntimeError('native render incomplete')
 hashes={digest(f) for f in d.glob('frame-*.png')}
 if not j['static'] and n>1 and len(hashes)<2:raise RuntimeError('科学几何采样无画面变化')
 vf=['-vf',f'scale={w}:{h},fps=30,tpad=stop_mode=clone:stop_duration=1'] if smoke or preview else []
 subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(rate),'-start_number','1','-i',str(d/'frame-%04d.png'),*vf,'-frames:v',str(frames),'-an','-c:v','libx264','-preset','veryfast' if smoke or preview else 'slow','-crf','23' if smoke or preview else '16','-threads','2','-pix_fmt','yuv420p',str(out)],check=True,timeout=300)
 v=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames','-of','json',str(out)]))['streams'][0]
 assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(w,h,'30/1',frames)
 rep=dict(engine=j['engine'],backend='Cycles sampled solver geometry',source_fps=rate,simulation_samples=j['source_frames'],rendered_frames=n,distinct_frames=len(hashes),preview=smoke or preview,mapping=j['checks']['display'],scene=str(scene))
 rep['camera_unified']=camera_report
 if camera_plan:rep.update(camera_v2=camera_plan,source_map=mapping)
 atomic(d/'report.json',rep);return rep
