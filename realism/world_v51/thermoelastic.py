"""一维单向热-力耦合：显式热扩散 -> 自由热膨胀。非双向、非三维有限元。"""
import numpy as np
def solve(n=101,duration=2.0):
 L=.1; diffusivity=8.4e-5; expansion=23e-6; baseline=293.15; rise=50.
 x=np.linspace(0,L,n);dx=x[1]-x[0]
 # 两端固定基准温度，初始正弦温度扰动；自由杆，无轴向外载。
 steps=int(np.ceil(duration/(.4*dx**2/diffusivity)));dt=duration/steps;ratio=diffusivity*dt/dx**2
 T=baseline+rise*np.sin(np.pi*x/L)
 for _ in range(steps):T[1:-1]+=ratio*(T[:-2]-2*T[1:-1]+T[2:])
 strain=expansion*(T-baseline);displacement=np.trapezoid(strain,x)
 expected=expansion*rise*2*L/np.pi*np.exp(-diffusivity*(np.pi/L)**2*duration)
 error=abs(displacement-expected)
 assert ratio<=.5 and error<1e-7
 return dict(scope='1D one-way thermal-to-mechanical free rod; no feedback or stress',nodes=n,time_s=duration,steps=steps,stability_ratio=ratio,expansion_m=float(displacement),analytic_m=float(expected),absolute_error_m=float(error))
if __name__=='__main__':
 import json
 a=solve(51);b=solve(101);assert b['absolute_error_m']<a['absolute_error_m'];print(json.dumps(dict(coarse=a,fine=b,convergence='passed'),indent=2))
