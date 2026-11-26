"""均匀绝热恒压反应器验收：数值曲线，不是空间火焰传播。"""
import json, math, pathlib
import cantera as ct
import numpy as np
root=pathlib.Path(__file__).resolve().parent
out=root/'tests/cantera';out.mkdir(parents=True,exist_ok=True)
gas=ct.Solution('gri30.yaml')
gas.TP=1300,ct.one_atm
gas.set_equivalence_ratio(1,'CH4','O2:1,N2:3.76')
h0=gas.enthalpy_mass
r=ct.IdealGasConstPressureReactor(gas,clone=True)
net=ct.ReactorNet([r])
net.rtol=1e-9;net.atol=1e-15
rows=[]
for t in np.linspace(0,.1,101):
    net.advance(float(t))
    g=r.phase
    rows.append(dict(t_s=float(t),temperature_K=float(g.T),pressure_Pa=float(g.P),enthalpy_J_kg=float(g.enthalpy_mass),mass_fraction_sum=float(sum(g.Y)),mole_fractions={k:float(g[k].X[0]) for k in ('CH4','O2','CO2','H2O')}))
err=max(abs(x['enthalpy_J_kg']-h0) for x in rows)
p_err=max(abs(x['pressure_Pa']-ct.one_atm) for x in rows)
mass_err=max(abs(x['mass_fraction_sum']-1) for x in rows)
assert all(math.isfinite(x['temperature_K']) for x in rows)
assert rows[-1]['temperature_K']>rows[0]['temperature_K']+300
assert err<10 and p_err<1 and mass_err<1e-8
data=dict(engine='Cantera',version=ct.__version__,model='zero-dimensional homogeneous adiabatic constant-pressure reactor',mechanism='gri30.yaml',initial_temperature_K=1300,pressure_Pa=ct.one_atm,frames=rows,checks=dict(enthalpy_max_abs_error_J_kg=err,pressure_max_abs_error_Pa=p_err,mass_fraction_max_error=mass_err))
(out/'data.json').write_text(json.dumps(data,indent=2))
report=dict(status='solver_verified',version=ct.__version__,temperature_initial_K=rows[0]['temperature_K'],temperature_final_K=rows[-1]['temperature_K'],samples=len(rows),**data['checks'])
(out/'report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,ensure_ascii=False))
