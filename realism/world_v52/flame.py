"""Cantera一维自由传播预混火焰基准；非三维空间燃烧或烟雾。"""
import cantera as ct,numpy as np,json,sys
from pathlib import Path
d=Path(sys.argv[1]);d.mkdir(parents=True,exist_ok=True)
gas=ct.Solution('gri30.yaml');gas.TP=300,ct.one_atm;gas.set_equivalence_ratio(1,'CH4','O2:1,N2:3.76')
f=ct.FreeFlame(gas,width=.03);f.transport_model='mixture-averaged';f.set_refine_criteria(ratio=4,slope=.15,curve=.2)
f.solve(loglevel=0,auto=True)
coarse=float(f.velocity[0]);n0=len(f.grid)
f.set_refine_criteria(ratio=3,slope=.08,curve=.12);f.solve(loglevel=0,auto=False)
fine=float(f.velocity[0]);flux=f.density*f.velocity
err=float(np.max(abs(flux-flux[0]))/abs(flux[0]));mass=float(np.max(abs(f.Y.sum(axis=0)-1)));refine=abs(fine-coarse)/abs(fine)
assert f.T[-1]>1500 and err<.01 and mass<1e-6 and refine<.05
np.savez(d/'flame.npz',x=f.grid,T=f.T,velocity=f.velocity,Y=f.Y)
r=dict(scope='1D steady premixed flame; not 3D, not turbulent, no smoke',nodes_coarse=n0,nodes_fine=len(f.grid),relative_speed_refinement=refine,mass_flux_relative_error=err,mass_fraction_error=mass,temperature_initial_K=float(f.T[0]),temperature_final_K=float(f.T[-1]),version=ct.__version__)
(d/'report.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
