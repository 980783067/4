"""V5.2 科学实验：三维周期流、双向线性热弹性、连续体损伤。"""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.ndimage import map_coordinates
from scipy.sparse import diags
from scipy.optimize import minimize

def flow(n,dt=.01,duration=.5):
 # 周期盒 2π，ABC Beltrami流，投影谱法求解不可压Navier-Stokes。
 x=np.arange(n)*2*np.pi/n;X,Y,Z=np.meshgrid(x,x,x,indexing='ij')
 u0=np.array([np.sin(Z)+np.cos(Y),np.sin(X)+np.cos(Z),np.sin(Y)+np.cos(X)])
 k=np.fft.fftfreq(n,1/n);K=np.array(np.meshgrid(k,k,k,indexing='ij'));k2=np.sum(K*K,axis=0);den=np.where(k2==0,1,k2);mask=np.all(abs(K)<=n//3,axis=0)
 nu=.1
 def rhs(u):
  h=np.fft.fftn(u,axes=(1,2,3));w=np.fft.ifftn(1j*np.cross(K,h,axisa=0,axisb=0,axisc=0),axes=(1,2,3)).real
  f=np.fft.fftn(np.cross(u,w,axisa=0,axisb=0,axisc=0),axes=(1,2,3))*mask
  f-=K*np.sum(K*f,axis=0)/den
  return np.fft.ifftn(f-nu*k2*h,axes=(1,2,3)).real
 rng=np.random.default_rng(52);p=rng.uniform(1.8,4.3,(64,3));tracks=[p.copy()];fields=[u0.copy()]
 def sample(u,p):
  return np.stack([map_coordinates(a,(p*n/(2*np.pi)).T,order=3,mode='grid-wrap') for a in u],axis=-1)
 u=u0.copy();steps=round(duration/dt)
 for i in range(steps):
  a=rhs(u);b=rhs(u+dt*a/2);c=rhs(u+dt*b/2);e=rhs(u+dt*c);new=u+dt*(a+2*b+2*c+e)/6
  mid=p+dt*sample(u,p)/2;p+=dt*sample((u+new)/2,mid);u=new
  if (i+1)%max(1,steps//10)==0:tracks.append(p.copy());fields.append(u.copy())
 ref=u0*np.exp(-nu*duration);err=float(np.max(abs(u-ref)));div=float(np.max(abs(np.fft.ifftn(1j*np.sum(K*np.fft.fftn(u,axes=(1,2,3)),axis=0)))))
 energy=float(np.mean(np.sum(u*u,axis=0))/2);assert err<1e-8 and div<1e-9 and abs(energy-1.5*np.exp(-2*nu*duration))<1e-8
 return dict(grid=n,steps=steps,viscosity=nu,max_velocity_error=err,divergence_max=div,kinetic_energy=energy,scope='3D periodic ABC benchmark; no free surface, no turbulence validation'),np.array(tracks),np.array(fields)

def thermo():
 # u=U sin(kx), T=Theta cos(kx)，温度驱动应力、应变率反向驱动温度。
 rho=2700.;E=70e9;c=900.;T0=293.15;alpha=23e-6;beta=E*alpha;k=np.pi/.1;conductivity=200.;a=conductivity/(rho*c)
 def rhs(t,y,back=True):
  U,V,Th=y;return [V,(-E*k*k*U+beta*k*Th)/rho,-a*k*k*Th-(beta*T0*k/(rho*c)*V if back else 0)]
 ts=np.linspace(0,.0003,121);initial=[0.,0.,10.]
 def run(back,tol):return solve_ivp(lambda t,y:rhs(t,y,back),[0,ts[-1]],initial,t_eval=ts,rtol=tol,atol=tol*1e-3,method='DOP853')
 a1=run(True,1e-8);b=run(True,1e-10);one=run(False,1e-10);assert a1.success and b.success and one.success
 U,V,Th=b.y;energy=.5*(rho*V*V+E*k*k*U*U+rho*c/T0*Th*Th);power=conductivity*k*k*Th*Th/T0
 residual=abs(energy[-1]-energy[0]+np.trapezoid(power,ts))/energy[0]
 delta=float(np.max(abs(Th-one.y[2])));err=float(np.max(abs(a1.y-b.y)))
 assert residual<1e-5 and delta>.001 and err<1e-3
 return dict(scope='1D linear thermoelastic Fourier mode; two-way feedback, no 3D FEM',relative_energy_residual=float(residual),temperature_feedback_K=delta,tolerance_refinement_max_absolute=err),ts,b.y

def damage(n=101):
 # 一维 AT2 梯度损伤变分模型，位移控制、局部韧度降低；非三维裂纹。
 x=np.linspace(0,1,n);dx=x[1]-x[0];ell=.05;gc=.004*(1-.5*np.exp(-((x-.5)/.06)**2));E=1.;old=np.zeros(n);history=[]
 B=diags([-np.ones(n-1),np.ones(n-1)],[0,1],shape=(n-1,n),format='csr')/dx
 gmid=(gc[1:]+gc[:-1])/2
 for load in np.linspace(0,.16,17):
  d=old.copy()
  for _ in range(120):
   g=(1-(d[1:]+d[:-1])/2)**2+1e-5;stress=load/(dx*np.sum(1/g));strain=stress/g
   def fg(q):
    mid=(q[1:]+q[:-1])/2;grad=B@q
    val=.5*E*dx*np.sum(((1-mid)**2+1e-5)*strain**2)+dx*np.sum(gc*q*q/(2*ell))+.5*dx*ell*np.sum(gmid*grad**2)
    cell=-.5*E*dx*(1-mid)*strain**2
    jac=dx*gc*q/ell+dx*ell*(B.T@(gmid*grad));jac[:-1]+=cell;jac[1:]+=cell
    return val,jac
   fit=minimize(fg,d,jac=True,bounds=list(zip(old,np.ones(n))),method='L-BFGS-B',options={'ftol':1e-13,'gtol':1e-8,'maxiter':300})
   assert fit.success
   change=np.max(abs(fit.x-d));d=fit.x
   if change<1e-6:break
  else:raise RuntimeError('damage alternating iteration did not converge')
  assert np.min(d-old)>-1e-9;old=d.copy();history.append(d.copy())
 a=np.array(history);assert a[-1].max()>.5 and abs(x[a[-1].argmax()]-.5)<.08
 return dict(scope='1D AT2 continuum gradient damage; not 3D crack geometry',nodes=n,max_damage=float(a[-1].max()),localization_x=float(x[a[-1].argmax()]),irreversibility_violation=float(max(0,-np.diff(a,axis=0).min()))),x,a
