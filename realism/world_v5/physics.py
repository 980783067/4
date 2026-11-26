"""V5 参数化地球近地面钢球自由落体：SI单位、空气二次阻力、数值收敛检验。"""
import math,json,subprocess,sys
from pathlib import Path
from realism.render_v32.manager import BLENDER,atomic,digest
ROOT=Path(__file__).resolve().parents[2]
CAT={'earth-drop':('python-rk4','钢球从静止释放至首次接触水平地面；标准重力与静止空气二次阻力；不模拟碰撞。参数 radius_m 0.015~0.08、height_m 0.25~1.5（球底离地高度）。钢密度7850 kg/m³、空气密度1.225 kg/m³、阻力系数0.47为假设值；画面时间按配音重映射。')}
KEYS={'radius_m','height_m'}
def validate(p):
 if set(p)!=KEYS:raise ValueError('钢球参数不完整')
 for k,lo,hi in [('radius_m',.015,.08),('height_m',.25,1.5)]:
  v=p[k]
  if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(k+'越界')
def solve(p,d):
 validate(p);d.mkdir(parents=True,exist_ok=False)
 r,h=p['radius_m'],p['height_m'];rho=7850.;air=1.225;cd=.47;g=9.80665
 volume=4*math.pi*r**3/3;mass=volume*rho;area=math.pi*r*r;k=air*cd*area/(2*mass)
 # 解析式仅作独立验算；运动用四阶RK积分求出。
 terminal=math.sqrt(g/k);beta=math.sqrt(g*k)
 impact=math.acosh(math.exp(k*h))/beta
 n=121
 def accel(v):return g-k*v*abs(v)
 def integrate(sub):
  dt=impact/(n-1)/sub;x=v=0.;rows=[dict(t_s=0.,z_m=h+r,v_m_s=0.)]
  for i in range(1,n):
   for _ in range(sub):
    a=accel(v);b=accel(v+a*dt/2);c=accel(v+b*dt/2);e=accel(v+c*dt)
    x+=dt*(v+2*(v+a*dt/2)+2*(v+b*dt/2)+(v+c*dt))/6
    v+=dt*(a+2*b+2*c+e)/6
   rows.append(dict(t_s=i*impact/(n-1),z_m=h+r-x,v_m_s=v))
  return rows
 a,b=integrate(1),integrate(2)
 err=max(abs(q['z_m']-w['z_m']) for q,w in zip(a,b))
 ref=max(abs(q['z_m']-(h+r-math.log(math.cosh(beta*q['t_s']))/k)) for q in b)
 vel=max(abs(q['v_m_s']-terminal*math.tanh(beta*q['t_s'])) for q in b)
 assert err<1e-6 and ref<1e-6 and vel<1e-6 and abs(b[-1]['z_m']-r)<1e-6 and all(q['z_m']>=r-1e-6 for q in b)
 assert all(q['z_m']>=w['z_m'] and q['v_m_s']<=w['v_m_s'] for q,w in zip(b,b[1:]))
 data=dict(radius_m=r,height_m=h,mass_kg=mass,volume_m3=volume,density_kg_m3=rho,air_density_kg_m3=air,drag_coefficient=cd,gravity_m_s2=g,impact_time_s=impact,trajectory=b)
 atomic(d/'trajectory.json',data)
 with (d/'blender.log').open('w') as f:
  subprocess.run(['/usr/bin/nice','-n','19',str(BLENDER),'-b','-t','1','--python-exit-code','1','--python',str(ROOT/'realism/world_v5/scene.py'),'--',str(d)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=90)
 checks=dict(display='121 time-uniform solver samples; narration retimes physical duration; no post-impact motion',convergence_error_m=err,analytic_position_error_m=ref,analytic_velocity_error_m_s=vel,impact_time_s=impact,impact_speed_m_s=b[-1]['v_m_s'],mass_kg=mass)
 checks['camera']=json.loads((d/'camera-report.json').read_text())
 j=dict(engine='python-rk4',kind='native_scene',file='scene.blend',model='Steel sphere in still air, constant quadratic drag, before contact only',parameters=p,checks=checks,source_frames=n,static=False,source='fresh numerical solve',artifacts={f.name:digest(f) for f in d.iterdir() if f.is_file()})
 atomic(d/'manifest.json',j);return d/'manifest.json'
