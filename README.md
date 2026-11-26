# ConcatStudio · Science Video Studio V4.1

面向科学科普的本地 AI 视频制作流水线：Codex 编导 → 工况规划 → 专业求解器 → 数值校验 → Blender Cycles/Three.js → 中文配音与英文字幕 → Concat 剪辑 → FFmpeg 质检。

## 当前状态
macOS Intel 上验证了 RC 参数化求解、悬臂梁参数化求解、Codex 自动规划及低清渲染基础链路。V4.1 完整视频端到端及其他平台尚未验收。除RC和铝梁外其余工况为固定基准，独立镜头不等于多物理场耦合。数值验证不等于全部解说的事实核验。

## 完整工具清单

V4.1统一调度22个受限工况，包含CalculiX、OpenFOAM、Taichi、自研六种模型和Blender内置物理/建模。Project Chrono 未验收。参见 [完整工具清单](docs/TOOLS.md) 和 [历史数值验收](docs/verified-advanced.json)。

## 安装
需要 Python 3.12、Node.js、FFmpeg/FFprobe、Codex CLI（自行登录）、Blender 3.6、Concat（自行从官方来源获取）、Chrome（Three.js 分支）。Edge-TTS 默认需要网络。

```bash
python3 -m pip install -r requirements.txt
npm ci
```

设置 BLENDER_BIN 和 CONCAT_BIN 为可执行文件路径，默认使用 ~/Applications 下的应用。科学工具使用独立 conda-forge 环境，详见 docs/SETUP.md；不随仓库分发第三方二进制、模型、环境或素材。

## 使用

```bash
./create-video.sh --auto-science "3V、2kΩ、1μF的理想RC电容充电" --plan-only
./create-video.sh --auto-science "3V、2kΩ、1μF的理想RC电容充电" --solve-only
./create-video.sh --auto-science "3V、2kΩ、1μF的理想RC电容充电" --smoke
python3 studio.py --resume output/任务目录
```

正式渲染不加预览参数。模型不支持时停止，不自动降级。配置与数据留存于 jobs/ 和 output/。

## 许可证
本仓库自有源码采用 MIT；第三方工具及其资产遵循各自许可证，不属于本仓库授权范围。

V4.1新增14个工况已通过本机求解基准，完整视频及全新电脑仍未验收。详见 [V4.1](realism/science_v41/README.md)。
