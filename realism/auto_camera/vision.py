"""视觉审查：仅发送本任务试拍图；严格 JSON，失败关闭闸门。"""
import json,subprocess,math,shutil,hashlib
from pathlib import Path
AXES=('realism','composition','lighting','clarity','aesthetics')
ACTIONS=('accept','wider','closer','alternate_angle','brighter','darker','more_samples')
def validate(j):
 if not isinstance(j,dict) or set(j)!={'scores','issues','action','reason'}:raise ValueError('视觉返回字段错误')
 if not isinstance(j['scores'],dict) or set(j['scores'])!=set(AXES):raise ValueError('评分维度不符')
 if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=10 for x in j['scores'].values()):raise ValueError('评分越界')
 if j['action'] not in ACTIONS or not isinstance(j['issues'],list) or any(not isinstance(x,str) or len(x)>500 for x in j['issues']) or not isinstance(j['reason'],str) or len(j['reason'])>1500:raise ValueError('视觉反馈格式错误')
 return j
def passed(j):
 return j['action']=='accept' and min(j['scores'].values())>=6 and sum(j['scores'].values())/5>=7
def review(image,d,shot,attempt=0,context=None):
 image=Path(image).resolve();d=Path(d).resolve()
 if not image.is_relative_to(d) or image.suffix.lower()!='.png' or not image.is_file():raise ValueError('仅允许任务试拍PNG')
 tag=shot if context is None else 'unified';out=d/f'vision-{tag}-{attempt}.json';log=d/f'vision-{tag}-{attempt}.log'
 out.unlink(missing_ok=True)
 schema={"type":"object","properties":{"scores":{"type":"object","properties":{k:{"type":"number"} for k in AXES},"required":list(AXES),"additionalProperties":False},"issues":{"type":"array","items":{"type":"string"}},"action":{"type":"string","enum":list(ACTIONS)},"reason":{"type":"string"}},"required":["scores","issues","action","reason"],"additionalProperties":False}
 sp=d/'vision-schema.json';sp.write_text(json.dumps(schema))
 prompt='你是科学视频摄影质检员。仅依据附加的真实试拍图片观察主体与画面，禁止使用工具或读取其他文件。分别对 realism（视觉写实性）、composition、lighting、clarity、aesthetics 打0-10分。考虑这是低清试拍，不将采样噪声自动等同于物理错误；如不能看清，明确拒绝。合格须每项>=6且平均>=7。描述画面可见细节和问题（中文），选择一个修正动作；不可凭图片判断科学物理正确性。镜头类型：'+shot+'。仅返回指定JSON。'
 if context:prompt+=' 科学表达类型：'+context+'。对数据可视化，realism 评价材质和表达方式是否符合其示意性质，不要求把不可见量画成实拍。'
 exe=shutil.which('codex')
 if not exe:raise RuntimeError('Codex不可用')
 with log.open('w') as f:
  subprocess.run([exe,'exec','--skip-git-repo-check','--ephemeral','--sandbox','read-only','-C',str(d),'-i',str(image),'--output-schema',str(sp),'-o',str(out),prompt],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=70,check=True)
 j=validate(json.loads(out.read_text()))
 return dict(result=j,accepted=passed(j),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),provider='Codex image input',scope='subjective visual assessment, not physical truth')
if __name__=='__main__':
 import sys
 p=Path(sys.argv[1]);print(json.dumps(review(p,p.parent,sys.argv[2]),ensure_ascii=False))
