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

## 安装

需要 Python 3.12、Node.js、FFmpeg/FFprobe、Codex CLI（自行登录）、Blender 3.6、Concat（从官方获取）、Chrome（Three.js 路线）。首次安装参考 [SETUP](docs/SETUP.md)；[工具清单](docs/TOOLS.md)。

```bash
git clone https://github.com/980783067/4.git concatstudio
cd concatstudio
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
```

设置 BLENDER_BIN、CONCAT_BIN 指定本机程序路径。科学求解器按需独立安装，素材需自行获取。Codex 图像审查会向服务提交当前任务试拍 PNG；Edge-TTS 默认也需要联网。纯离线不是默认模式。

## 使用

```bash
./create-video.sh --world "钢球自由落体" --plan-only
./create-video.sh --world --plan-file realism/world_v5/test-plan.json --solve-only
./create-video.sh --world --plan-file realism/world_v5/test-plan.json --smoke
./create-video.sh --world --plan-file realism/world_v52/test-plan.json --solve-only
python3 studio.py --resume output/任务目录
```

--smoke 为低清低源帧率预览，不代表真实30FPS渲染；正式模式不加预览参数。任务保存在 jobs/ 和 output/。新摄影版本需新建任务，不混用旧渲染检查点。模型或摄影失败会停止并记录报告。

## 许可证

本仓库自有源码采用 MIT；第三方应用、求解器、模型和素材保留其各自许可，不随本仓库授权或分发。未包含账号、凭据、私人任务、渲染缓存或第三方二进制。
