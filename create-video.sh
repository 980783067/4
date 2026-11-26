#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
source "$ROOT/scripts/env.sh"
if [[ $# -lt 1 ]]; then echo "用法: $0 '视频主题' [--smoke]"; exit 2; fi
if [[ "$1" == "--auto-science" || "$1" == "--world" ]]; then
    shift
    exec nice -n 10 python3 "$ROOT/realism/science_v4/dispatch.py" "$@"
fi
# 经过实际验证的科学计算基准算例；原有自由主题入口保持不变。
if [[ "$1" == "--science" ]]; then
    [[ $# -ge 2 ]] || { echo "用法: $0 --science <cantera|ngspice|meep|lammps|fenicsx|fenicsx-elastic|elmer|paraview>"; exit 2; }
    ENGINE="$2"
    shift 2
    JOBFILE=$(python3 "$ROOT/realism/science_engines/create_job.py" "$ENGINE")
    exec nice -n 10 python3 "$ROOT/studio.py" --job "$JOBFILE" "$@"
fi
TOPIC="$1"
shift
JOB="$ROOT/jobs/$(date +%Y%m%d_%H%M%S)_$$"
mkdir -p "$JOB"
# Codex 只负责创作任务文案、场景，不需要解除沙箱。
codex exec --skip-git-repo-check -C "$ROOT" --sandbox workspace-write "阅读 AGENTS.md。针对主题：$TOPIC，在 $JOB 中生成 job.json 及逐句分镜脚本。job.json 必须含 title、sentences（每项 zh、en）和 shots（与 sentences 等长，每项 backend、scene）。写实镜头默认 backend=cycles，Blender Python 脚本导出 build(scene,frames)，复用 realism/realism_lib.py 的 HDRI/PBR/摄影机；逻辑演示可选 backend=three，JS 模块导出 createScene(THREE,w,h)。至少一个 Cycles 主镜头。只写本次任务文件，不运行渲染，不修改其他文件。"
test -s "$JOB/job.json"
python3 -c 'import json,sys,pathlib;p=pathlib.Path(sys.argv[1]);j=json.loads(p.read_text());assert len(j["shots"])==len(j["sentences"]) and any(s["backend"]=="cycles" for s in j["shots"]);assert all((p.parent/s["scene"]).is_file() for s in j["shots"])' "$JOB/job.json"
python3 "$ROOT/studio.py" --job "$JOB/job.json" "$@"
