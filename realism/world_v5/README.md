# 真实世界引擎 V5.0 初版
入口 ./create-video.sh --world '主题' --plan-only / --solve-only / --smoke / --motion-preview
沿用 V4.1 的 Codex 主题解析、工况白名单、科学报告、Cycles、Edge TTS、Concat 合成及断点恢复。
新增 earth-drop 可参数化钢球（真实米制几何、密度、质量、近地面重力、假设空气阻力、RK4收敛和解析验算、121组位置样本、PBR材质与摄影机）。
预览为低帧率渲染并补帧重复；正式输出为30FPS渲染，但物理时间按旁白重映射；不声称实时等速。没有碰撞、实测材质、空气湍流或全面实验验证。
自动主题可输入任意字符串，未覆盖工况必须拒绝，而不是伪造求解。此版本不代表任意现实世界物理均已实现。
验收：./create-video.sh --world --plan-file realism/world_v5/test-plan.json --solve-only
