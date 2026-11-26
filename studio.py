#!/usr/bin/env python3
# 复用原有 Edge-TTS 配音与逐句字幕功能；使用 Concat 真正编辑和导出。
import argparse, datetime, json, math, pathlib, subprocess, sys, re
from concat_client import Client,ROOT
from audio_pipeline import audio_subtitles, seconds
def run(args):
    print("执行",args[0],flush=True)
    subprocess.run(list(map(str,args)),check=True,timeout=1800,cwd=ROOT)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--job",default=str(ROOT/"job.json"))
    p.add_argument("--resume",help="恢复已有任务输出目录")
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--motion-preview",action="store_true",help="低分辨率真实连续渲染预览，非静帧推镜")
    args=p.parse_args()
    if args.smoke and args.motion_preview:p.error("两种预览模式不能同时使用")
    from realism.render_v32.manager import digest,atomic
    import fcntl
    if args.resume:
        work=pathlib.Path(args.resume).expanduser().resolve()
        if not work.is_relative_to(ROOT/"output"):raise ValueError("仅允许恢复本工作室任务")
        frozen=json.loads((work/"task.json").read_text())
        jobfile=pathlib.Path(frozen["jobfile"])
        if digest(jobfile)!=frozen["job_sha256"]:raise RuntimeError("原任务已修改")
        args.smoke=frozen["smoke"];args.motion_preview=frozen["motion_preview"]
    else:
        jobfile=pathlib.Path(args.job).expanduser().resolve()
        work=ROOT/"output"/datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        work.mkdir(parents=True)
        atomic(work/"task.json",dict(jobfile=str(jobfile),job_sha256=digest(jobfile),smoke=args.smoke,motion_preview=args.motion_preview))
    lock=(work/".task.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    job=json.loads(jobfile.read_text())
    w,h=(540,960) if (args.smoke or args.motion_preview) else (1080,1920)
    report={"status":"started","work":str(work)}
    try:
        old=work/"report.json"
        if args.resume and old.exists() and json.loads(old.read_text()).get("status")=="verified":
            report=json.loads(old.read_text());return
        if "science" in job:
            from realism.science_engines.video_adapter import prepare,render as render_science
            saved=work/"science-ready.json"
            if saved.exists():
                m=json.loads(saved.read_text());manifest=pathlib.Path(m["path"])
                if digest(manifest)!=m["sha256"]:raise RuntimeError("科学清单已改变")
                j=json.loads(manifest.read_text())
                for n,sha in j.get("artifacts",{}).items():
                    if digest(manifest.parent/n)!=sha:raise RuntimeError("科学数据已改变: "+n)
            elif job["science"]["engine"]=="fenicsx-elastic":
                from realism.cycles_v3.bridge import prepare_elastic
                manifest=prepare_elastic(work/"science")
            else:
                manifest=prepare(job["science"]["engine"],work/"science")
            atomic(saved,dict(path=str(manifest),sha256=digest(manifest)))
            report["science_manifest"]=str(manifest)
        if "v4" in job:
            from realism.science_v4.dispatch import solve_all,render_all
            report["science_v4"]=solve_all(job,work)
        audio_ready=work/"audio-ready.json"
        if audio_ready.exists():
            m=json.loads(audio_ready.read_text());audio=work/"narration.wav";sub=work/"english.srt"
            for n,sha in m.items():
                if digest(work/n)!=sha:raise RuntimeError("配音缓存损坏: "+n)
            dur=seconds(audio)
        else:
            audio,sub,dur=audio_subtitles(job,work)
            atomic(audio_ready,{p.name:digest(p) for p in [audio,sub,*work.glob("voice_*.wav")]})
        frames=math.ceil(dur*30)
        if "science" in job:
            (work/"frames").mkdir(exist_ok=True)
            source=work/"visual.mp4"
            backend=job["science"].get("backend","cycles")
            if backend=="cycles":
                from realism.cycles_v3.bridge import render as render_cycles
                report["science_render"]=render_cycles(manifest,source,w,h,frames,preview=args.motion_preview,smoke=args.smoke)
            elif backend=="2d":
                if not (args.smoke or args.motion_preview):raise ValueError("正式科学视频禁止2D兼容后端；请使用Cycles")
                report["science_render"]=render_science(manifest,source,w,h,frames)
            else:raise ValueError("未知科学渲染后端: "+backend)
        elif "v4" in job:
            source,timing=render_all(job,work,w,h,args.smoke,args.motion_preview,report["science_v4"])
            report["render_shots"]=timing
        elif "shots" in job:
            from realism.hybrid_render import render
            source,timing=render(job,jobfile,work,w,h,args.smoke,args.motion_preview)
            report["render_shots"]=timing
        else:
            scene=(jobfile.parent/job["scene"]).resolve()
            run(["node",ROOT/"render.mjs",work/"frames",scene,w,h,frames])
            source=work/"visual.mp4"
            run(["ffmpeg","-y","-v","error","-framerate","30","-i",work/"frames/frame-%06d.jpg","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",source])
        def sec(s):
            a,b,c=s.replace(",",".").split(":")
            return int(a)*3600+int(b)*60+float(c)
        caps=[]
        for block in sub.read_text().strip().split("\n\n"):
            lines=block.splitlines();a,b=lines[1].split(" --> ")
            caps.append(dict(start=sec(a),end=sec(b),text="\n".join(lines[2:])))
        out=work/"final.mp4"
        edit_name="edit" if not (work/"edit").exists() else "edit-"+datetime.datetime.now().strftime("%H%M%S_%f")
        project=str(work/edit_name)
        with Client() as c:
            c.call("project_create",dict(location=str(work),name=edit_name,video=dict(width=w,height=h,rateNum=30,rateDen=1)))
            for track,media in [("T1",source),("T2",audio)]:
                m=c.call("media_import",dict(path=project,file=str(media)))["createdId"]
                c.call("clip_add",dict(path=project,mediaId=m,trackId=track,start=0))
            c.call("captions_add",dict(path=project,captions=caps,offsetY=.35,style=dict(fontSize=.025,maxWidth=.9,strokeWidth=.002)))
            c.call("project_save",dict(path=project))
            print("时间轴",json.dumps(c.call("timeline_read",dict(path=project)),ensure_ascii=False),flush=True)
            started=c.call("export_start",dict(path=project,output=str(out),codec="h264",preset="veryfast" if (args.smoke or args.motion_preview) else "slow",crf=23 if (args.smoke or args.motion_preview) else 16))
            print("导出启动",started,flush=True)
            jid=started.get("job") or started.get("id") or started.get("jobId")
            if not jid:raise RuntimeError(str(started))
            while True:
                result=c.call("export_wait",dict(job=jid,timeoutSeconds=30),timeout=45)
                print("导出结果",result,flush=True)
                if result.get("state")!="running":break
            if result.get("state")!="done":raise RuntimeError(str(result))
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)]))
        v=next(s for s in meta["streams"] if s["codec_type"]=="video")
        a=next(s for s in meta["streams"] if s["codec_type"]=="audio")
        assert (v["width"],v["height"])==(w,h) and abs(float(meta["format"]["duration"])-dur)<.3
        run(["ffmpeg","-v","error","-i",out,"-f","null","-"])
        loud=subprocess.run(["ffmpeg","-hide_banner","-i",str(out),"-vn","-af","volumedetect","-f","null","-"],capture_output=True,text=True,check=True).stderr
        peak=re.search(r"max_volume: (-?[\d.]+) dB",loud)
        assert peak and float(peak.group(1))>-50,"音频静音"
        report.update(status="verified",video=str(out),duration=seconds(out),resolution=f"{w}x{h}",peak_db=float(peak.group(1)),project=project,captions=len(caps))
        # 成功后删除可重新生成的临时帧，防止磁盘堆满。
        import shutil
        # 逐帧检查点保留，只有显式清理才能删除。
        if args.smoke or args.motion_preview:shutil.rmtree(work/"frames",ignore_errors=True)
    except BaseException as e:
        report.update(status="failed",error=str(e));raise
    finally:
        (work/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
