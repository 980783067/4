"""V5.1 事件精确求解：法向恢复系数碰撞及水平库仑滑动；无空气阻力/变形。"""
import math,subprocess,json
from pathlib import Path
from realism.render_v32.manager import BLENDER,atomic,digest
ROOT=Path(__file__).resolve().parents[2];G=9.80665
CAT={
 'outdoor-bounce':('event-analytic','户外刚性钢球垂直落下、与刚性地面反弹；忽略空气阻力、转动和接触形变，恢复系数为假设；radius_m 0.03~0.08,height_m 0.2~0.8,restitution 0.2~0.8。'),
 'outdoor-slide':('event-analytic','木块在水平岩石面受库仑动摩擦减速至停止；忽略空气阻力、转动、变形；friction 0.2~0.8,speed_m_s 0.3~1.2。')}
RANGES={'outdoor-bounce':{'radius_m':(.03,.08),'height_m':(.2,.8),'restitution':(.2,.8)},'outdoor-slide':{'friction':(.2,.8),'speed_m_s':(.3,1.2)}}
KEYS={k:set(v) for k,v in RANGES.items()}
def validate(k,p):
 if set(p)!=KEYS[k]:raise ValueError('V5.1 参数不完整')
 for key,(lo,hi) in RANGES[k].items():
  v=p[key]
  if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(key+'越界')
def calculate(k,p):
 validate(k,p)
 if k=='outdoor-bounce':
  r,h,e=(p[x] for x in ('radius_m','height_m','restitution'));m=7850*4*math.pi*r**3/3
  t0=math.sqrt(2*h/G);u=G*t0;duration=t0+2*e*u/G
  def state(t):
   if t<t0:return h-.5*G*t*t,-G*t
   a=t-t0;return max(0,e*u*a-.5*G*a*a),e*u-G*a
  def position(t):return [0,0,r+state(t)[0]]
  checks=dict(mass_kg=m,impact_time_s=t0,impact_speed_m_s=u,rebound_height_m=e*e*h,energy_loss_J=.5*m*u*u*(1-e*e),restitution=e)
  assert abs(state(t0+e*u/G)[0]-e*e*h)<1e-10 and abs(state(duration)[0])<1e-10
  # 用独立速度-位置步进积分核对首次触地时间及反弹顶点。
  dt=1/10000;z=h;v=0;t=0;max_z=0;hit=None
  while t<duration+dt:
   old=v;v-=G*dt;z+=.5*(old+v)*dt;t+=dt
   if z<=0:
    if hit is None:hit=t;z=0;v=-e*v
    else:break
   if hit is not None:max_z=max(max_z,z)
  assert hit is not None and abs(hit-t0)<2*dt and abs(max_z-e*e*h)<.001
  checks.update(independent_impact_error_s=abs(hit-t0),independent_rebound_error_m=abs(max_z-e*e*h))
 else:
  mu,v0=p['friction'],p['speed_m_s'];a=mu*G;duration=v0/a;distance=v0*v0/(2*a);m=.12*.08*.06*650
  def position(t):return [-distance/2+v0*t-.5*a*t*t,0,.03]
  n=1000;dt=duration/n;x=0;v=v0
  for _ in range(n):
   w=max(0,v-a*dt);x+=(v+w)*dt/2;v=w
  error=abs(x-distance);energy=.5*m*v0*v0;work=mu*m*G*distance
  assert error<1e-8 and abs(energy-work)<1e-8 and v<1e-8
  checks=dict(mass_kg=m,stop_time_s=duration,stop_distance_m=distance,friction_force_N=mu*m*G,energy_loss_J=energy,work_balance_error_J=abs(energy-work),independent_position_error_m=error)
 rows=[dict(t_s=duration*i/240,position_m=position(duration*i/240)) for i in range(241)]
 assert all(all(math.isfinite(x) for x in row['position_m']) and row['position_m'][2]>=0 for row in rows)
 return dict(profile=k,parameters=p,duration_s=duration,trajectory=rows,checks=checks)
def solve(k,p,d):
 d.mkdir(parents=True,exist_ok=False);data=calculate(k,p);atomic(d/'trajectory.json',data)
 with (d/'blender.log').open('w') as f:
  subprocess.run(['/usr/bin/nice','-n','19',str(BLENDER),'-b','-t','1','--python-exit-code','1','--python',str(ROOT/'realism/world_v51/scene.py'),'--',str(d)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=420)
 checks=dict(data['checks'],display='241 uniform physical-time samples; retimed for narration; idealized contact; no deformation')
 checks['camera']=json.loads((d/'camera-report.json').read_text())
 checks['camera_v2']=json.loads((d/'camera-v2-report.json').read_text())
 j=dict(engine='event-analytic',kind='native_scene',file='scene.blend',model=CAT[k][1],parameters=p,checks=checks,source_frames=241,static=False,source='fresh calculation',artifacts={f.name:digest(f) for f in d.iterdir() if f.is_file()})
 atomic(d/'manifest.json',j);return d/'manifest.json'
