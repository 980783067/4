# Taichi CPU 计算粒子在均匀重力下的运动，和解析解比较。
import taichi as ti, numpy as np, pathlib,json
ti.init(arch=ti.cpu,cpu_max_num_threads=2,default_fp=ti.f64)
N=256
p=ti.Vector.field(3,dtype=ti.f64,shape=N);v=ti.Vector.field(3,dtype=ti.f64,shape=N)
@ti.kernel
def init():
 for i in p:
  p[i]=ti.Vector([float(i)*0.001,0.,2.]);v[i]=ti.Vector([1.,0.,0.])
@ti.kernel
def step(dt:ti.f64):
 for i in p:
  a=ti.Vector([0.,0.,-9.80665]);p[i]+=v[i]*dt+0.5*a*dt*dt;v[i]+=a*dt
init();rows=[]
for i in range(61):
 if i%10==0:rows.append({'time':i/120,'positions':p.to_numpy().tolist()})
 if i<60:step(1/120)
z=float(p.to_numpy()[0,2]);expected=2-.5*9.80665*.5**2
assert abs(z-expected)<1e-8,(z,expected)
out=pathlib.Path(__file__).parent/'tests/taichi';out.mkdir(exist_ok=True)
(out/'report.json').write_text(json.dumps({'status':'verified','particles':N,'z_m':z,'analytic_m':expected,'absolute_error_m':abs(z-expected)},indent=2))
(out/'trajectory.json').write_text(json.dumps(rows))
print('TAICHI_VERIFIED',z,expected,flush=True)
