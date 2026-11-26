# 完整工具体系与接入边界
## 独立科学求解/后处理工具（10项已通过本机基准验收）
| 工具 | 功能 | 当前入口 |
|---|---|---|
| ngspice | 电子电路 | V4参数化RC |
| FEniCSx | 有限元、弹性 | V4参数化固定铝梁及稳态基准 |
| Cantera | 化学动力学 | V4固定均匀反应器 |
| Meep | FDTD电磁波 | V4固定基准 |
| LAMMPS | 分子动力学 | V4固定基准 |
| Elmer FEM | 热传导等 | V4固定热方程基准 |
| ParaView | 科学数据后处理，非求解器 | V4固定基准 |
| CalculiX | 固体有限元 | V4.1固定基准 |
| OpenFOAM | CFD流体力学 | V4.1固定方腔基准 |
| Taichi | 数值计算/粒子模拟 | V4.1固定重力基准 |

Project Chrono：本地环境存在，pychrono导入失败，未验收，不计入上述10项。

## Blender内置功能
Bullet刚体碰撞/摩擦/惯性、Cloth布料、Mantaflow液体、Soft Body软体、Geometry Nodes程序化建模均有本机基准验收。Cycles和EEVEE为渲染器，不计入独立求解器；PBR/HDRI为材质和光照技术。

## 自有数值模型
Fourier热扩散、Laplace静电场、Biot–Savart磁场、Snell/Fresnel光学、离散脆性弹簧链、Euler激波管。这些是受限数值模型而非六种独立安装的软件。

## 视频制作
Codex CLI、Python、Node.js、Three.js、Puppeteer、Chrome、Blender、Concat、Edge-TTS、FFmpeg/FFprobe；macOS say为显式离线配音选项。

详细验收指标见 verified-advanced.json；这些是历史本机报告，并非干净安装后的新测试。

上述自研及Blender内置模块也已纳入V4.1固定工况调度。

## V5.x 与摄影 V4 新增
Python RK4、解析事件求解、NumPy 谱法及 SciPy ODE/AT2 数值模型；Nishita 天空与程序化 PBR；Codex 图像输入质检、自主跟拍及曝光反馈。28 项工况详见 realism/auto_camera/coverage-unified.json；全量摄影和成片尚未完成实测。
