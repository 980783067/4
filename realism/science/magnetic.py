"""磁静态 Biot-Savart：圆形电流环轴线上数值积分与解析解比较。"""
import numpy as np, math
from solve import save
mu0=4*math.pi*1e-7;I=2.;R=.05;n=720
phi=(np.arange(n)+.5)*2*math.pi/n
source=np.stack([R*np.cos(phi),R*np.sin(phi),np.zeros(n)],axis=1)
dl=np.stack([-R*np.sin(phi),R*np.cos(phi),np.zeros(n)],axis=1)*2*math.pi/n
z=np.linspace(-.15,.15,61);B=[]
for zz in z:
 r=np.array([0,0,zz])-source
 B.append((mu0*I/(4*math.pi)*np.sum(np.cross(dl,r)/np.linalg.norm(r,axis=1)[:,None]**3,axis=0)).tolist())
B=np.array(B);ref=mu0*I*R**2/(2*(R**2+z**2)**1.5);err=float(np.max(abs(B[:,2]-ref)))
assert err<1e-12 and np.max(abs(B[:,:2]))<1e-12
save('magnetic',{'model':'magnetostatic Biot-Savart circular loop; not transient Maxwell waves','current_A':I,'radius_m':R,'centre_B_T':float(B[30,2]),'max_error_T':err},{'z_m':z.tolist(),'B_T':B.tolist(),'radius_m':R,'current_A':I})
