#!/usr/bin/env bash
# 官方固定版本 + SHA256 校验；仅安装到项目 .local，绝不覆盖系统应用。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$ROOT/.local/Blender.app"
if [[ -e "$dest" ]]; then echo "已有 $dest，请检查后重试"; exit 1; fi
case "$(uname -m)" in x86_64) arch=x64;; arm64) arch=arm64;; *) exit 2;; esac
v=3.6.23
file="blender-$v-macos-$arch.dmg"
base=https://download.blender.org/release/Blender3.6
tmp="$(mktemp -d)"
mounted=0
cleanup(){ if [[ "$mounted" == 1 ]]; then hdiutil detach "$tmp/mount" >/dev/null || true; fi; rm -rf "$tmp"; }
trap cleanup EXIT
curl -fSL --retry 2 --max-time 900 "$base/$file" -o "$tmp/$file"
curl -fsSL --retry 2 --max-time 45 "$base/blender-$v.sha256" -o "$tmp/checksums"
expected="$(awk -v f="$file" '$2==f || $2=="*"f {print $1}' "$tmp/checksums")"
[[ "$expected" =~ ^[0-9a-fA-F]{64}$ ]]
actual="$(shasum -a 256 "$tmp/$file" | awk '{print $1}')"
[[ "$expected" == "$actual" ]]
mkdir -p "$tmp/mount" "$ROOT/.local"
hdiutil attach -readonly -nobrowse -mountpoint "$tmp/mount" "$tmp/$file" >/dev/null
mounted=1
ditto "$tmp/mount/Blender.app" "$tmp/Blender.app"
test -x "$tmp/Blender.app/Contents/MacOS/Blender"
mv "$tmp/Blender.app" "$dest"
echo "Blender $v 安装完成（官方校验通过）"
