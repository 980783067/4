"""只将已验证的数值模型接入自动视频。"""
from pathlib import Path
import numpy as np
from realism.render_v32.manager import atomic,digest
from realism.world_v52.models import flow,thermo,damage
CAT={
 'abc-flow-3d':('numpy-spectral','固定三维周期ABC不可压流，32³格点、无量纲、粘性衰减；显示64个被动追踪点，不是水滴或真实自由液面。'),
 'thermoelastic-two-way':('scipy-ode','固定一维线性热弹性模态，温度-位移双向耦合；以温度扰动标量显示，不是三维形变。'),
 'continuum-damage-1d':('scipy-at2','固定一维AT2连续体梯度损伤，降低局部韧度、准静态加载；显示损伤场而不是三维破碎。')}
def solve(k,d):
 d.mkdir(parents=True,exist_ok=False)
 if k=='abc-flow-3d':
  r,p,f=flow(32);np.save(d/'particles.npy',p);np.save(d/'velocity.npy',f)
  j=dict(kind='particles',file='particles.npy',model=CAT[k][1],checks=r)
 elif k=='thermoelastic-two-way':
  r,t,y=thermo();np.savez(d/'coupled.npz',t=t,displacement=y[0],velocity=y[1],temperature=y[2])
  j=dict(kind='curve',x=t.tolist(),y=y[2].tolist(),xunit='s',xscale=1,yunit='K perturbation',model=CAT[k][1],checks=r)
 elif k=='continuum-damage-1d':
  r,x,a=damage(101);np.savez(d/'damage.npz',x=x,damage=a);np.save(d/'field.npy',np.repeat(a[:,:,None],2,axis=2))
  j=dict(kind='field',file='field.npy',field_label='AT2 damage (dimensionless)',model=CAT[k][1],checks=r)
 else:raise ValueError(k)
 j.update(engine=CAT[k][0],source='fresh solver execution',artifacts={f.name:digest(f) for f in d.iterdir() if f.is_file()})
 atomic(d/'manifest.json',j);return d/'manifest.json'
