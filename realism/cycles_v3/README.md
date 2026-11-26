# V3.0 科学求解器与 Blender Cycles
科学任务默认 Cycles CPU，原 2D 后端仅限预览，可在 job.json 的 science.backend 中显式设为 2d。
七种基准数据：曲线（Cantera、ngspice、Elmer）、粒子（LAMMPS）、场面（Meep）、静态节点（FEniCSx、ParaView）。
新增 fenicsx-elastic：真实有限元位移，准静态载荷，显示放大300倍；非真实动态振动。
运行：./create-video.sh --science fenicsx-elastic --smoke
--smoke 为低清2fps检查，--motion-preview 为6fps连续预览；正式为1080x1920 30fps逐帧，CPU两线程、128采样（关闭自适应采样）。
保留 scene.blend、manifest.json、mapping.json、cycles.log、report.json。失败不自动退回2D。
标量指示柱、假彩色、场高度、辅助灯光均为显示映射，不代表真实形变或实测光照。
LAMMPS 尚未处理周期边界跨越插值。Elmer 尚未导出空间温度网格；Cantera 仅均匀反应器，无真实空间火焰。

V3.1 正式科学模式禁止缩放与补帧，原生1080x1920、30fps、128采样；逐帧检查尺寸及编码帧数，CRF16。预览不受正式标准限制。
