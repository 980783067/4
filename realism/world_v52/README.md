# V5.2 数字物理实验室（基础验收版）
入口：./create-video.sh --world '主题' --plan-only / --solve-only / --smoke / --motion-preview
新增三个固定基准工况：abc-flow-3d（3D周期ABC流的谱法求解、被动追踪点）；thermoelastic-two-way（一维线性模态双向耦合）；continuum-damage-1d（一维AT2梯度损伤）。
采用原V4自动规划、科学清单、Cycles数据示意渲染及合成路由。物理数值验收不等于视觉验收；本次未测试新工况的完整视频或AI自动规划。
3D流体16³和32³对照解析基准通过；并非自由表面液体、工程级湍流或高精度真实水流。
AT2仅101节点算例通过，尚未完成网格收敛、二维或三维裂纹验证。双向热弹性通过能量和容差检查，不是三维耦合。
solar.py提供近似地理太阳位置，昼夜基准测试通过；未接入场景自动规划，不含折射或实测气象。
flame.py为Cantera一维稳态预混火焰实验，当前超时未验收，禁止纳入自动白名单；非空间三维燃烧。
旧V5.1户外场景及摄影机保留。自动真实摄影质量验证、三维高精度液体、三维断裂、空间燃烧和双向多场三维求解待研发。
验收：./create-video.sh --world --plan-file realism/world_v52/test-plan.json --solve-only
