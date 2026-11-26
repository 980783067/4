"""事件导演：分镜、低清曝光试拍、有限次调整；物理轨迹只读。"""
import bpy,json,math,os
from pathlib import Path
import numpy as np
from mathutils import Vector
from .director import direct
from .events import plan
from .exposure import metrics,acceptable,adjust
def run(scene,obj,data,d):
 p=plan(data);first,last=scene.frame_start,scene.frame_end
 original=(scene.render.resolution_x,scene.render.resolution_y,scene.cycles.samples,scene.render.filepath,scene.view_settings.exposure,scene.render.resolution_percentage)
 initial_camera=scene.camera
 shots=[]
 for idx,s in enumerate(p['shots']):
  scene.frame_start=s['start'];scene.frame_end=s['end']
  rp=d/('camera-shot-%d.json'%idx)
  context=[Vector((0,0,0))] if s['shot']=='wide' or p['event']=='collision' else []
  target={'wide':.07,'medium':.19,'close':.34}[s['shot']]
  result=direct(scene,[obj],rp,context_points=context,intent='overview' if s['shot']=='wide' else 'auto',target_area=target)
  cam=scene.camera;cam.name='V2 %02d %s'%(idx,s['shot'])
  # 试拍代表帧，使用 PNG 经过色彩管理后的显示像素，不修改物理灯光。
  scene.frame_set((s['start']+s['end'])//2);scene.camera=cam
  scene.render.resolution_x=128;scene.render.resolution_y=228;scene.render.resolution_percentage=100;scene.cycles.samples=2
  exposure=0.;attempts=[]
  for attempt in range(3):
   scene.view_settings.exposure=exposure
   file=d/('camera-shot-%d-test-%d.png'%(idx,attempt));scene.render.filepath=str(file)
   bpy.ops.render.render(write_still=True)
   im=bpy.data.images.load(str(file),check_existing=False)
   # PNG byte image buffer uses display encoded values; cross-checked against Pillow.
   a=np.array(im.pixels[:],dtype=np.float32).reshape(im.size[1],im.size[0],4)[:,:,:3];bpy.data.images.remove(im)
   a=np.clip(a,0,1)
   m=metrics(a);passed=acceptable(m);attempts.append(dict(exposure_ev=exposure,metrics=m,passed=passed))
   if passed:break
   exposure=adjust(m,exposure)
  cam['v2_exposure']=float(attempts[-1]['exposure_ev'])
  visual=None
  if os.environ.get('CONCAT_CAMERA_V3','1')=='1':
   if not attempts[-1]['passed']:raise RuntimeError('基础曝光未达标，不能进入视觉审查')
   from .v3 import refine
   cam,result,visual=refine(scene,obj,d,idx,s,cam,result,cam['v2_exposure'],context)
   s['vision_v3']=visual
  s.update(camera=cam.name,geometry=result,exposure_attempts=attempts,quality_passed=bool(attempts[-1]['passed']))
  shots.append(s)
  scene.render.resolution_x,scene.render.resolution_y,scene.cycles.samples,scene.render.filepath,scene.view_settings.exposure,scene.render.resolution_percentage=original
 # 相机标记只在镜头边界切换，渲染器按帧显式应用曝光。
 scene.frame_start=first;scene.frame_end=last
 for m in list(scene.timeline_markers):
  if m.camera:scene.timeline_markers.remove(m)
 for s in shots:
  m=scene.timeline_markers.new(s['shot'],frame=s['start']);m.camera=bpy.data.objects[s['camera']]
 scene.frame_set(first);scene.camera=bpy.data.objects[shots[0]['camera']]
 p['status']='verified' if all(s['quality_passed'] for s in shots) else 'quality_failed'
 p['vision_required']=os.environ.get('CONCAT_CAMERA_V3','1')=='1'
 p['vision_status']='verified' if p['vision_required'] and all(s.get('vision_v3',{}).get('status')=='verified' for s in shots) else 'not_requested'
 p['scope']='geometric shot selection and rendered luminance checks; optional V3 model visual feedback; per-shot exposure; no macro optics or fracture recognition'
 (d/'camera-v2-report.json').write_text(json.dumps(p,ensure_ascii=False,indent=2))
 scene['camera_v2']=json.dumps(p,ensure_ascii=False)
 if p['status']!='verified':raise RuntimeError('自动曝光三次试拍仍不合格，拒绝成片')
 return p
