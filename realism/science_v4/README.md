# 科学智能调度 V4.0
入口：./create-video.sh --auto-science '主题' --smoke
--plan-only 仅由 Codex 生成计划；--solve-only 生成计划并执行数值检查；--motion-preview 连续低清预览；无参数为正式1080x1920/30fps/128采样。--plan-file 可重放人工或AI计划。
逐镜头计划：profile/law/reason/zh/en/parameters；不支持主题列在 unsupported，程序停止，不伪造科学结果。
RC和固定几何铝梁支持受限参数；其余六种工况仅固定基准，不能泛化。ParaView是后处理。独立镜头不是耦合求解。
每个镜头隔离求解数据、SHA256、数值检查；完成后按实际配音时长逐镜头渲染、拼接，再沿用Concat导出及FFmpeg质检。
数值校验仅针对具体数学模型；不证明所有解说准确，仍需独立资料核查。原始渲染帧、缓存、工程保留。恢复用 studio.py --resume 输出任务目录。
