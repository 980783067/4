"""统一摄影闸门：独立衍生场景，不覆盖求解器场景或历史渲染检查点。"""
import json, subprocess, os
from pathlib import Path
from realism.render_v32.manager import BLENDER, digest, atomic
ROOT=Path(__file__).resolve().parents[2]
def prepare(scene, folder, manifest):
    scene=Path(scene).resolve(); folder=Path(folder).resolve()
    d=folder/'camera-unified-v4'; d.mkdir(exist_ok=True)
    out=d/'directed.blend'; report=d/'report.json'
    j=json.loads(Path(manifest).read_text())
    spec=dict(scene_sha256=digest(scene),manifest_sha256=digest(manifest),script_sha256=digest(Path(__file__).with_name('unified_blender.py')),vision_sha256=digest(Path(__file__).with_name('vision.py')))
    if report.exists():
        r=json.loads(report.read_text())
        if r.get('status')=='verified' and r.get('spec')==spec and out.exists() and digest(out)==r.get('scene_sha256'):
            return out,r
    if (folder/'queue.json').exists():
        raise RuntimeError('已有原渲染检查点，请创建新生产任务，禁止混用摄影场景')
    cfg=d/'config.json';atomic(cfg,dict(spec=spec,manifest=str(Path(manifest).resolve()),out=str(d)))
    with (d/'worker.log').open('a') as log:
        subprocess.run(['/usr/bin/nice','-n','19',str(BLENDER),'-b',str(scene),'-t','1','--python-exit-code','1','--python',str(Path(__file__).with_name('unified_blender.py')),'--',str(cfg)],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
    r=json.loads(report.read_text())
    if r.get('status')!='verified' or r.get('spec')!=spec or digest(out)!=r.get('scene_sha256'):raise RuntimeError('统一摄影验收失败')
    return out,r
