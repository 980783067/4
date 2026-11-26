#!/usr/bin/env bash
# 安装器：不使用 sudo，不修改 shell 配置，不覆盖既有科学环境。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
MODE=full
BREW=1
CHECK=0
for a in "$@"; do
  case "$a" in
    --core) MODE=core;;
    --full) MODE=full;;
    --check) CHECK=1;;
    --no-brew) BREW=0;;
    -h|--help) echo "Usage: bash install.sh [--core|--full] [--check] [--no-brew]"; exit 0;;
    *) echo "未知参数: $a" >&2; exit 2;;
  esac
done
if [[ "$(uname -s)" != Darwin ]]; then
  echo "当前版本仅支持 macOS 安装；Linux/Windows 尚未适配。" >&2; exit 2
fi
echo "ConcatStudio 安装：$MODE / $(uname -m) / macOS $(sw_vers -productVersion)"
source "$ROOT/scripts/env.sh"
missing=0
pending=0
status(){ printf '%-18s %s\n' "$1" "$2"; }
bad(){ status "$1" "缺失或未通过：$2"; missing=$((missing+1)); }
manual(){ status "$1" "需人工处理：$2"; pending=$((pending+1)); }
brew_pkg(){
  [[ "$CHECK" == 0 && "$BREW" == 1 ]] || return 1
  command -v brew >/dev/null || return 1
  HOMEBREW_NO_AUTO_UPDATE=1 brew install "$@"
}
ensure_cmd(){
  if command -v "$1" >/dev/null; then status "$1" OK; return; fi
  if brew_pkg "$2" && command -v "$1" >/dev/null; then status "$1" OK; else bad "$1" "请安装 $2"; fi
}
# 主 Python 精确使用 3.12；旧版不自动升级系统。
if ! command -v python3.12 >/dev/null; then
  brew_pkg python@3.12 || true
fi
if command -v python3.12 >/dev/null; then status Python3.12 OK; else bad Python3.12 "请安装 Python 3.12"; fi
ensure_cmd node node
ensure_cmd npm node
if command -v node >/dev/null && ! node -e "if(Number(process.versions.node.split('.')[0])<22)process.exit(1)"; then bad Node "需要 Node.js 22 或更新版"; fi
ensure_cmd ffmpeg ffmpeg
if ! command -v ffprobe >/dev/null; then bad ffprobe "请安装 FFmpeg"; fi
if [[ "$CHECK" == 0 && "$missing" != 0 ]]; then
  echo "核心命令缺失；安装后重跑。Homebrew 可从 https://brew.sh/ 自行安装。"; exit 1
fi
if [[ "$CHECK" == 0 ]]; then
  free=$(df -Pk "$ROOT" | awk 'NR==2{print $4}')
  min=5242880
  [[ "$MODE" == full ]] && min=15728640
  if [[ "$free" -lt "$min" ]]; then echo "可用空间不足（core 5GiB / full 15GiB 最低预检）"; exit 1; fi
  mkdir -p .local jobs output
  lock="$ROOT/.local/install.lock"
  if ! mkdir "$lock" 2>/dev/null; then echo "已有安装正在运行或上次中断；确认无安装进程后移除 .local/install.lock 再重试。"; exit 1; fi
  trap 'rmdir "$lock" 2>/dev/null || true' EXIT
  if [[ ! -x .venv/bin/python ]]; then python3.12 -m venv .venv; fi
  .venv/bin/python -m pip install -r requirements.txt
  npm ci --no-audit --no-fund
  if ! command -v codex >/dev/null; then
    npm install --prefix "$ROOT/.local/node" --no-audit --no-fund @openai/codex
  fi
  source "$ROOT/scripts/env.sh"
  # npm --prefix 安装的可执行文件位于 node_modules/.bin。
  export PATH="$ROOT/.local/node/node_modules/.bin:$PATH"
  if [[ -z "${BLENDER_BIN:-}" ]]; then
    bash scripts/install-blender.sh
    source "$ROOT/scripts/env.sh"
  fi
  .venv/bin/python scripts/install-assets.py
fi
if [[ -x .venv/bin/python ]] && .venv/bin/python -c 'import numpy, scipy, PIL, matplotlib, edge_tts; from realism.science_v4.dispatch import CAT; assert len(CAT)==28' >/dev/null 2>&1; then
  status "Python 环境/28路由" OK
else bad "Python 环境" "运行安装器初始化 .venv"; fi
if command -v node >/dev/null && node -e "require.resolve('three');require.resolve('puppeteer-core')" >/dev/null 2>&1; then status "Node 依赖" OK; else bad "Node 依赖" "运行 npm ci"; fi
if [[ -n "${BLENDER_BIN:-}" && -x "$BLENDER_BIN" ]] && "$BLENDER_BIN" --version 2>/dev/null | grep -q '^Blender 3\.6\.'; then status Blender "3.6 可执行"; else bad Blender "需要 Blender 3.6；如已安装其他版请设置 BLENDER_BIN"; fi
if [[ -n "${CONCAT_BIN:-}" && -x "$CONCAT_BIN" ]]; then status Concat "可执行（未进行导出测试）"; else manual Concat "从官方渠道安装并设置 CONCAT_BIN"; fi
if command -v codex >/dev/null; then
  if codex login status >/dev/null 2>&1; then status Codex "已登录（视觉服务未测试）"; else manual Codex "运行 codex login"; fi
else bad Codex "未安装"; fi
if [[ -x "${CHROME_BIN:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}" ]]; then status Chrome OK; else manual Chrome "Three.js 路线需要 Chrome，可自行安装并设置 CHROME_BIN"; fi
if [[ -x .venv/bin/python ]] && .venv/bin/python scripts/install-assets.py --check; then status HDRI OK; else bad HDRI "缺少或校验失败"; fi
if [[ "$MODE" == full ]]; then
  E="$ROOT/realism/science_engines"; A="$ROOT/realism/advanced"
  M="${MICROMAMBA_BIN:-$(command -v micromamba || true)}"
  if [[ -z "$M" && "$CHECK" == 0 ]]; then
    brew_pkg micromamba || true
    M="$(command -v micromamba || true)"
  fi
  export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$ROOT/.local/mamba}"
  conda_env(){
    local prefix="$1" probe="$2"; shift 2
    if [[ ! -x "$prefix/bin/$probe" && "$CHECK" == 0 && -n "$M" ]]; then
      # 不覆盖部分安装或用户已有环境。
      if [[ ! -e "$prefix" ]]; then "$M" create -y -p "$prefix" -c conda-forge "$@" || true; fi
    fi
    local module=""
    case "$(basename "$prefix")" in meep) module=meep;; fenicsx) module=dolfinx;; paraview) module=paraview.simple;; esac
    if [[ -x "$prefix/bin/$probe" ]] && { [[ -z "$module" ]] || QT_QPA_PLATFORM=offscreen "$prefix/bin/python" -c "import $module" >/dev/null 2>&1; }; then status "$(basename "$prefix")" "依赖可用（未求解）"; else bad "$(basename "$prefix")" "科学环境未就绪；参阅 docs/SETUP.md"; fi
  }
  conda_env "$E/envs/ngspice" ngspice ngspice
  conda_env "$E/envs/lammps" lmp lammps=2024.08.29 python=3.11
  conda_env "$E/envs/meep" python pymeep python=3.11
  conda_env "$E/envs/fenicsx" python fenics-dolfinx mpich python=3.11
  conda_env "$E/envs/paraview" python paraview python=3.11
  conda_env "$A/envs/calculix" ccx calculix
  py_env(){
    local prefix="$1" module="$2"; shift 2
    if [[ "$CHECK" == 0 && ! -e "$prefix" ]]; then
      python3.12 -m venv "$prefix" && "$prefix/bin/python" -m pip install "$@" || true
    fi
    if [[ -x "$prefix/bin/python" ]] && "$prefix/bin/python" -c "import $module" >/dev/null 2>&1; then status "$module" "可导入（未求解）"; else bad "$module" "环境未就绪"; fi
  }
  py_env "$E/venv" cantera cantera numpy
  py_env "$A/envs/taichi" taichi taichi numpy
  if [[ -x "$E/envs/elmer/bin/ElmerSolver" && -f "$E/elmer-build/fem/tests/heateq_bdf2/TempDist.sif" ]]; then status Elmer "程序与算例存在"; else manual Elmer "按 docs/SETUP.md 安装编译及官方算例"; fi
  if [[ -f "${OPENFOAM_BASHRC:-$A/openfoam-unpack/OpenFOAM-v2406.app/Contents/Resources/etc/bashrc}" || -f /Volumes/OpenFOAM-v2406/etc/bashrc ]]; then status OpenFOAM "配置存在"; else manual OpenFOAM "安装 v2406，设置 OPENFOAM_BASHRC"; fi
fi
printf '\n检查结果：缺失 %s，人工步骤 %s。此检查不等于完整视频验收。\n' "$missing" "$pending"
echo "数值验证：./create-video.sh --world --plan-file realism/world_v52/test-plan.json --solve-only"
echo "视频试拍：./create-video.sh --world --plan-file realism/world_v5/test-plan.json --smoke"
if [[ "$missing" != 0 || "$pending" != 0 ]]; then exit 1; fi
