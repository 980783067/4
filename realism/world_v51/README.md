# V5.1 真实地球环境引擎（基础增量）
继续使用 ./create-video.sh --world '主题' --plan-only / --solve-only / --smoke / --motion-preview。
新增两个可参数化模型 outdoor-bounce、outdoor-slide，使用事件解析解与独立数值检查，241个均匀物理时间样本。画面按解说重映射，不是实时时间。恢复系数、摩擦、密度为模型假设；不包含空气阻力、接触应力、形变、旋转或破碎。
环境：Nishita大气散射+太阳灯，默认38度高度角与135度方位角，非真实地理时刻太阳位置或辐照度标定。程序化PBR七类：岩石、泥土、木材、玻璃、水、钢、橡胶。非实物扫描，水材质不代表流体仿真。
热-力：thermoelastic.py 为一维单向热扩散到自由热膨胀验证算例；不在自动视频工况路由，非双向应力耦合。
质检：python3 realism/world_v51/quality.py reference.png render.png；需相同尺寸、构图、曝光且预先配准的真实参考图。只算MAE/RMSE/PSNR与极端亮度比例，不是感知或物理真实性评分。
验证：./create-video.sh --world --plan-file realism/world_v51/test-plan.json --solve-only
现有V4.1 FEM、Mantaflow、OpenFOAM、Cantera、脆性弹簧链保留。高精度三维断裂、真实自由液面、烟雾/空间燃烧、双向多物理耦合和实拍自动配准尚未实现或验收。正式原生30FPS需独立验收。
