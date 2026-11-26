# 安装器验证记录

Intel x86_64 macOS 12.7.6，本机已有 Python 3.12、Node 22、FFmpeg、Blender 3.6、Concat、Chrome 和 Codex 登录。独立开源工作树安装了 Python/Node 项目依赖及 HDRI；core 安装返回 0，安装前只读检查返回 1（缺三项），安装后只读检查返回 0（缺失 0，人工步骤 0）。
运行 V5.2 test-plan.json --solve-only：ABC 三维周期流、双向一维热弹性、AT2 一维损伤三项 numerical_checks_passed。
未验证：全新系统的 Homebrew、Blender DMG 自动安装、全量独立科学环境安装、Apple Silicon、完整成片。
