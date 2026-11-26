"""可重复的五类基础科学计算。SI单位（Sod算例采用无量纲量）；不是实物标定。"""
import numpy as np, math, pathlib,json
ROOT=pathlib.Path(__file__).resolve().parent
def save(name,meta,rows):
 d=ROOT/'tests'/name;d.mkdir(exist_ok=True)
 (d/'data.json').write_text(json.dumps(rows,separators=(',',':'),allow_nan=False))
 (d/'report.json').write_text(json.dumps(dict(status='verified',**meta),indent=2,allow_nan=False))
 print('VERIFIED',name,meta,flush=True)
def heat():
 # 一米棒，恒温两端，初始正弦温度扰动；一维热扩散显式有限差分。
 L=1.;alpha=1.1e-4;nx=101;x=np.linspace(0,L,nx);dx=x[1]-x[0];dt=.4*dx**2/alpha
 u=293.15+80*np.sin(np.pi*x/L);rows=[]
 for i in range(2001):
  if i%100==0:rows.append({'t_s':i*dt,'temperature_K':u.tolist()})
  if i==2000:break
  z=u.copy();z[1:-1]=u[1:-1]+alpha*dt/dx**2*(u[:-2]-2*u[1:-1]+u[2:]);u=z
 exact=293.15+80*np.sin(np.pi*x/L)*np.exp(-alpha*(np.pi/L)**2*2000*dt)
 err=float(np.max(abs(u-exact)));assert err<.02 and u.max()<373.15
 save('heat',{'model':'1D Fourier diffusion, fixed boundary temperature','alpha_m2_s':alpha,'time_s':2000*dt,'max_error_K':err}, {'x_m':x.tolist(),'frames':rows})
def electric():
 # 真空平行板间静电势 Laplace 方程，侧边绝缘 Neumann。数值迭代与线性解对照。
 nx=41;ny=21;L=.1;V=100.;dx=L/(nx-1);dy=dx
 p=np.zeros((ny,nx));p[:,-1]=V
 for i in range(40000):
  old=p.copy();p[1:-1,1:-1]=.25*(old[1:-1,:-2]+old[1:-1,2:]+old[:-2,1:-1]+old[2:,1:-1]);p[0,1:-1]=p[1,1:-1];p[-1,1:-1]=p[-2,1:-1]
  if np.max(abs(p-old))<1e-9:break
 ex=-np.gradient(p,dx,axis=1);ey=-np.gradient(p,dy,axis=0)
 err=float(np.max(abs(ex+V/L)));assert err<.01
 save('electric',{'model':'2D electrostatic Laplace equation; no magnetic or time-dependent Maxwell field','voltage_V':V,'gap_m':L,'max_field_error_V_m':err,'iterations':i+1},{'x_m':np.linspace(0,L,nx).tolist(),'y_m':np.arange(ny).tolist(),'dx_m':dx,'potential_V':p.tolist(),'Ex_V_m':ex.tolist(),'Ey_V_m':ey.tolist()})
def optics():
 # 介质交界面矢量方向与 Snell 定律；全反射、非偏振 Fresnel 反射率。
 def interface(a,n1,n2):
  s=n1/n2*math.sin(a)
  if abs(s)>1:return {'tir':True,'R':1.,'theta_t_deg':None}
  b=math.asin(s);ca,cb=math.cos(a),math.cos(b)
  rs=(n1*ca-n2*cb)/(n1*ca+n2*cb);rp=(n2*ca-n1*cb)/(n2*ca+n1*cb)
  return {'tir':False,'R':.5*(rs*rs+rp*rp),'theta_t_deg':math.degrees(b),'residual':abs(n1*math.sin(a)-n2*math.sin(b))}
 rows=[]
 for a in range(0,81,5):rows.append({'theta_i_deg':a,'n1':1.,'n2':1.5,**interface(math.radians(a),1,1.5)})
 t=interface(math.radians(30),1,1.5);tir=interface(math.radians(50),1.5,1)
 assert abs(t['theta_t_deg']-19.471220634)<1e-7 and tir['tir'] and max(r['residual'] for r in rows)<1e-12
 save('optics',{'model':'Snell and Fresnel, lossless planar dielectric','angle_30_deg':t['theta_t_deg'],'critical_angle_deg':math.degrees(math.asin(1/1.5)),'tir_at_50_deg':tir['tir']},{'frames':rows,'tir':tir})
def fracture():
 # 离散脆性弹簧链准静态位移加载；断裂阈值指定，非真实裂尖FEM。
 N=12;k=np.full(N,12000.);k[5]=6000.;threshold=np.full(N,120.);threshold[5]=60.
 compliance=1/k;rows=[];broken=None
 for displacement in np.linspace(0,.14,57):
  if broken is None:
   force=displacement/compliance.sum()
   if force>=min(threshold):broken=int(np.argmin(threshold));force=0.
  else:force=0.
  elong=force/k
  if broken is not None:elong[broken]=displacement
  positions=np.arange(N+1)*.05+np.r_[0,np.cumsum(elong)]
  rows.append({'displacement_m':float(displacement),'force_N':float(force),'broken_bond':broken,'positions_m':positions.tolist()})
 first=next(i for i,r in enumerate(rows) if r['broken_bond'] is not None)
 expected=60*compliance.sum()
 assert rows[first-1]['displacement_m']<expected<=rows[first]['displacement_m'] and rows[first]['force_N']==0 and broken==5
 save('fracture',{'model':'quasistatic brittle spring chain; conceptual fracture, not continuum crack prediction','break_bond':broken,'critical_displacement_m':expected,'sampled_break_displacement_m':rows[first]['displacement_m']},{'frames':rows,'rest_spacing_m':.05})
def gas():
 # 一维 Euler 守恒方程，Rusanov 通量；Sod 激波管，有限体积。
 gamma=1.4;nx=400;dx=1/nx;x=(np.arange(nx)+.5)*dx;rho=np.where(x<.5,1.,.125);p=np.where(x<.5,1.,.1);U=np.stack([rho,np.zeros(nx),p/(gamma-1)],axis=1)
 initial=U.sum(axis=0)*dx;t=0.;rows=[];boundary=np.zeros(3)
 def prim(A):
  r=A[:,0];v=A[:,1]/r;pp=(gamma-1)*(A[:,2]-.5*r*v*v);return r,v,pp
 def flux(A):
  r,v,p=prim(A);return np.stack([r*v,r*v*v+p,v*(A[:,2]+p)],axis=1),np.abs(v)+np.sqrt(gamma*p/r)
 for target in np.linspace(0,.2,21):
  while t<target-1e-13:
   a=np.vstack([U[0],U,U[-1]]);F,s=flux(a);dt=min(.4*dx/s.max(),target-t)
   f=.5*(F[:-1]+F[1:])-.5*np.maximum(s[:-1],s[1:])[:,None]*(a[1:]-a[:-1])
   U-=dt/dx*(f[1:]-f[:-1]);boundary+=dt*(f[0]-f[-1]);t+=dt
   r,v,p=prim(U);assert np.min(r)>0 and np.min(p)>0
  r,v,p=prim(U);rows.append({'t':float(t),'density':r.tolist(),'velocity':v.tolist(),'pressure':p.tolist()})
 err=float(np.max(abs(U.sum(axis=0)*dx-initial-boundary)));mask=(x>.57)&(x<.65);pm=float(p[mask].mean());vm=float(v[mask].mean())
 assert err<1e-10 and abs(pm-.30313)<.035 and abs(vm-.92745)<.08,(err,pm,vm)
 save('gas',{'model':'1D Euler finite volume Rusanov; Sod dimensionless shock tube','cells':nx,'time':t,'conservation_residual':err,'star_pressure':pm,'star_velocity':vm,'reference_pressure':.30313,'reference_velocity':.92745},{'x':x.tolist(),'frames':rows})
if __name__=='__main__':
 for fn in (heat,electric,optics,fracture,gas):fn()
