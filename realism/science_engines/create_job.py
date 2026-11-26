from pathlib import Path
import json,sys
r=Path(__file__).resolve().parents[2]
profiles={
'cantera':('均匀绝热反应器温度变化','在均匀绝热恒压反应器中，化学反应释放能量，温度发生变化。指示柱来自真实化学动力学求解，不代表空间火焰。','Chemical kinetics predicts the temperature in a homogeneous adiabatic reactor. This is not a spatial flame.'),
'ngspice':('电容为什么不是瞬间充满？','五伏电源接入一千欧电阻和一微法电容。真实电路求解显示，电容电压逐渐逼近五伏，而不是瞬间充满。','A 5 V source charges a 1 uF capacitor through 1 kOhm. The voltage rises gradually toward 5 V.'),
'meep':('电磁脉冲传播','二维时域有限差分方法求解麦克斯韦方程。曲面高度表示归一化电场分量，展示脉冲在计算区域内的传播。','A 2D FDTD simulation solves Maxwell equations. Surface height represents the normalized electric field component.'),
'lammps':('原子的分子动力学运动','一百零八个粒子在周期边界中运动。每个粒子的位置来自分子动力学计算，采用约化单位。','Molecular dynamics computes 108 particles in a periodic box using reduced units.'),
'fenicsx':('有限元稳态场','有限元求解二维拉普拉斯方程。颜色对应真实求解节点上的数值，这是稳态空间分布，而不是时间演化。','Finite elements solve a 2D Laplace equation. Colors show steady nodal values, not time evolution.'),
'elmer':('瞬态热传导','在给定材料参数和热源条件下，有限元计算温度变化。三维指示柱展示求解器报告的温度范数。','Finite element heat conduction produces a changing temperature norm under specified conditions.'),
'paraview':('有限元数据后处理','将有限元求解所得节点数据交给可视化工具处理。颜色表示原始稳态场数值，并不是另一次物理求解。','ParaView processes finite element nodal values. This is a steady field, not a new physics simulation.')}
profiles['fenicsx-elastic']=('悬臂梁为什么会弯曲？','铝梁左端固定，向下的载荷使它发生弹性弯曲。形变来自有限元节点位移，画面将位移放大三百倍，加载过程是准静态演示。','A fixed aluminium cantilever bends under load. FEM nodal displacements are magnified 300 times in a quasi-static illustration.')
n=sys.argv[1]
if n not in profiles: raise SystemExit('请选择: '+', '.join(profiles))
title,zh,en=profiles[n]
import datetime
d=r/'jobs'/('science-'+n+'-'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'));d.mkdir(parents=True)
p=d/'job.json';p.write_text(json.dumps(dict(title=title,science=dict(engine=n),sentences=[dict(zh=zh,en=en)]),ensure_ascii=False,indent=2))
print(p)

