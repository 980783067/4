# 中文配音统一入口：默认 Edge-TTS；仅显式设置离线模式时使用系统语音。
import os, subprocess, tempfile, time, wave, sys
from pathlib import Path

PYTHON = sys.executable
VOICE = "zh-CN-XiaoxiaoNeural"

def synthesize_wav(text, target, rate=24000, channels=1, voice=None):
    target=Path(target)
    if not text.strip(): raise ValueError("配音文本不能为空")
    target.parent.mkdir(parents=True, exist_ok=True)
    offline=os.environ.get("CODEX_OFFLINE_TTS","0")=="1"
    method="macos_say_Ting-Ting" if offline else "edge_tts"
    voice=voice or os.environ.get("CODEX_TTS_VOICE",VOICE)
    with tempfile.TemporaryDirectory(dir=target.parent) as td:
        td=Path(td); src=td/("speech.aiff" if offline else "speech.mp3")
        out=td/"speech.wav"
        for attempt in range(1 if offline else 3):
            try:
                src.unlink(missing_ok=True)
                cmd=["/usr/bin/say","-v","Ting-Ting","-o",str(src),text] if offline else [PYTHON,"-m","edge_tts","--voice",voice,"--text",text,"--write-media",str(src)]
                subprocess.run(cmd,check=True,timeout=40,capture_output=True)
                if src.stat().st_size<1000: raise RuntimeError("源音频过短")
                subprocess.run(["ffmpeg","-y","-v","error","-i",str(src),"-ac",str(channels),"-ar",str(rate),"-c:a","pcm_s16le",str(out)],check=True,timeout=30,capture_output=True)
                with wave.open(str(out)) as f:
                    if f.getnframes()<rate//4: raise RuntimeError("音频时长异常")
                    duration=f.getnframes()/rate
                    if not any(f.readframes(f.getnframes())): raise RuntimeError("音频完全静音")
                os.replace(out,target)
                print(f"[配音] {method} | {voice if not offline else 'Ting-Ting'} | {duration:.3f}s | {target.name}",flush=True)
                return target,method
            except Exception as exc:
                print(f"[配音] {method} 第{attempt+1}次失败：{type(exc).__name__}",flush=True)
                if offline or attempt==2: raise RuntimeError(f"{method} 配音失败，停止合成；未使用静音代替") from exc
                time.sleep(2*(attempt+1))
