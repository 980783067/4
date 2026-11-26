#!/usr/bin/env python3
# Codex 自动视频流水线：素材合成、配音、英文字幕、质量检查和相册交付
import argparse, datetime, json, pathlib, re, shutil, subprocess
ROOT=pathlib.Path(__file__).resolve().parent
def call(cmd,timeout=600,check=True):
    p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout)
    if check and p.returncode: raise RuntimeError("命令失败: "+str(cmd[0])+"\n"+p.stderr[-1600:])
    return p
def meta(path):
    return json.loads(call(["ffprobe","-v","error","-show_format","-show_streams","-of","json",path],timeout=25).stdout)
def seconds(path):
    return float(meta(path)["format"]["duration"])
def narrate(text,base):
    from voice_engine import synthesize_wav
    return synthesize_wav(text,base.with_suffix(".wav"),rate=48000,channels=2)[0]
def stamp(t):
    v=int(t*1000); h,v=divmod(v,3600000);m,v=divmod(v,60000);s,v=divmod(v,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{v:03d}"
def audio_subtitles(job,work):
    clips=[]; rows=[]; cursor=0
    for i,line in enumerate(job["sentences"]):
        if not line.get("zh") or not line.get("en"): raise ValueError("必须提供逐句中英配对文案")
        clip=narrate(line["zh"],work/f"voice_{i:02d}"); duration=seconds(clip)
        rows.extend([str(i+1),f"{stamp(cursor)} --> {stamp(cursor+duration)}",line["en"],""])
        cursor+=duration;clips.append(clip)
    sub=work/"english.srt";sub.write_text("\n".join(rows),encoding="utf-8")
    inp=[]
    for c in clips: inp+=["-i",c]
    flt="".join(f"[{i}:a]" for i in range(len(clips)))+f"concat=n={len(clips)}:v=0:a=1[a]"
    audio=work/"narration.wav"
    call(["ffmpeg","-y","-hide_banner","-loglevel","error"]+inp+
         ["-filter_complex",flt,"-map","[a]","-ac","2","-ar","48000",audio],timeout=100)
    return audio,sub,seconds(audio)
