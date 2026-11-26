# 仅从明确路径发现依赖，不读取或修改用户 shell 配置。
CS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -x "$CS_ROOT/.venv/bin/python" ]]; then
  export PATH="$CS_ROOT/.venv/bin:$PATH"
fi
if [[ -z "${BLENDER_BIN:-}" ]]; then
  for p in "$CS_ROOT/.local/Blender.app/Contents/MacOS/Blender" "$HOME/Applications/Blender.app/Contents/MacOS/Blender" "/Applications/Blender.app/Contents/MacOS/Blender"; do
    if [[ -x "$p" ]]; then export BLENDER_BIN="$p"; break; fi
  done
fi
if [[ -z "${CONCAT_BIN:-}" ]]; then
  for p in "$HOME/Applications/Concat.app/Contents/MacOS/concat" "/Applications/Concat.app/Contents/MacOS/concat"; do
    if [[ -x "$p" ]]; then export CONCAT_BIN="$p"; break; fi
  done
fi
if [[ -x "$CS_ROOT/.local/node/node_modules/.bin/codex" ]]; then
  export PATH="$CS_ROOT/.local/node/node_modules/.bin:$PATH"
fi
