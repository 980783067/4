# ConcatStudio · 科学视频自动制作系统

开源科学视频生产流水线：V5.2 数字物理实验室 + V4 自主摄影师（研发预览）。

## 完整流程

主题 → Codex 编导及中英分镜 → 白名单工况选择 → 真实数值求解 → 数值校验与数据清单 → Blender 三维场景 → 自主摄影、构图与曝光试拍 → Codex 图像质量审查及限次重拍 → Cycles 渲染 → Edge-TTS 中文配音与逐句英文字幕 → Concat 剪辑合成 → FFmpeg 解码、时长、规格及音量检查 → MP4。

普通主题支持 Blender/Three.js 分镜。科学路线不允许伪造求解或静默降级。渲染检查点可恢复，物理数据与摄影衍生场景分开存储。

## 工况与状态

- 28 种调度工况共享原生几何/数值可视化两条摄影入口；清单见 [摄影覆盖](realism/auto_camera/coverage-unified.json)。
- V5.0 落体、V5.1 回弹和滑动、V5.2 三维周期流、一维热弹性双向耦合和一维连续体损伤，见各模块 README。
- 自主摄影师包含全源帧取景、曝光统计、模型审查、有限重拍及钢球跟拍；未达标拒绝成片。
- 过去低清基础流水线曾验收通过；此次统一摄影更新仅确认路由、数值及试拍反馈，完整视频和全部工况逐项摄影尚未通过验收。正式1080×1920原生30FPS及全新电脑亦未验收。
- 标量、场与粒子数据的三维可视化不是实拍；各独立模型有明确假设，数值检查不等于科学解说全面核实或电影级画质。

## 一键安装（macOS）

在终端执行：

```bash
git clone https://github.com/980783067/4.git concatstudio && cd concatstudio && bash install.sh
```

已有仓库可直接运行 `bash install.sh`。默认尽可能安装完整科学依赖；`bash install.sh --core` 仅安装核心视频与内置数值模型；`bash install.sh --check` 只检查，`--no-brew` 禁止 Homebrew 安装。安装器使用项目独立环境，复用已有软件，不修改系统 shell 配置、不使用 sudo。已安装 Homebrew 时可补齐 Python 3.12、Node.js、FFmpeg、micromamba；若 Homebrew 不存在，按提示自行安装或准备依赖。

Blender 缺失时从官方发行目录下载固定 3.6.23 并验证 SHA-256；HDRI 从 Poly Haven 获取并校验。默认安装不会自动安装 Concat、Chrome、Elmer FEM 或 OpenFOAM，也不会替用户登录 Codex。未完成步骤会报告并返回非零状态；软件存在不等于数值或成片验收。完整安装建议预留至少 30 GiB；实际大小随求解器版本变化。详细见 [SETUP](docs/SETUP.md) 与 [工具清单](docs/TOOLS.md)。

Codex 图像审查会向服务提交当前任务试拍 PNG；Edge-TTS 默认联网。纯离线不是默认模式。当前仅在 Intel macOS 进行基础验证，Apple Silicon 尚待完整验收，Linux/Windows 尚不支持自动安装。

## 使用

```bash
./create-video.sh --world "钢球自由落体" --plan-only
./create-video.sh --world --plan-file realism/world_v5/test-plan.json --solve-only
./create-video.sh --world --plan-file realism/world_v5/test-plan.json --smoke
./create-video.sh --world --plan-file realism/world_v52/test-plan.json --solve-only
source scripts/env.sh && python3 studio.py --resume output/任务目录
```

--smoke 为低清低源帧率预览，不代表真实30FPS渲染；正式模式不加预览参数。任务保存在 jobs/ 和 output/。新摄影版本需新建任务，不混用旧渲染检查点。模型或摄影失败会停止并记录报告。

## 许可证

本仓库自有源码采用 MIT；第三方应用、求解器、模型和素材保留其各自许可，不随本仓库授权或分发。未包含账号、凭据、私人任务、渲染缓存或第三方二进制。
