# V4.1 全工具科学调度
统一入口：./create-video.sh --auto-science '主题' --plan-only / --solve-only / --smoke / --motion-preview
8个原工况加14个新增固定工况：CalculiX、OpenFOAM、Taichi、Fourier、静电Laplace、Biot–Savart、Snell/Fresnel、脆性链、Euler、Bullet、Cloth、Mantaflow、Soft Body、Geometry Nodes。
共22个工况，10种独立计算/后处理工具；Geometry Nodes是建模而非物理求解，ParaView是后处理。Chrono仍禁用，Python接口未验收。
只有RC和固定几何悬臂梁支持受限参数化；其他仅在主题匹配固定工况时使用。求解器串行运行、独立任务目录、SHA256验证。未支持的主题拒绝执行。
Blender内置物理先真实烘焙再保存最多16组求解网格；展示时间重映射、组间保持，不是连续逐帧物理采样。正式输出按30FPS原生渲染，但不能宣称30Hz连续物理运动。数值标量、场高度、点符号均为示意。
验收报告是单个模型的基准检查，不证明所有文案事实正确、复杂工况或跨求解器耦合正确。
