"""在V2曝光与几何约束上增加真实图像模型审查和有限重拍。"""
import bpy,json,os
from mathutils import Vector
import numpy as np
from .director import direct
from .exposure import metrics,acceptable,adjust
from .vision import review
from .feedback import revise
def trial(scene,cam,frame,d,tag,state):
 scene.frame_set(frame);scene.camera=cam
 scene.render.resolution_x=180;scene.render.resolution_y=320;scene.render.resolution_percentage=100
 scene.cycles.samples=state['samples'];scene.view_settings.exposure=state['ev']
 file=d/(tag+'.png');scene.render.filepath=str(file);bpy.ops.render.render(write_still=True)
 im=bpy.data.images.load(str(file),check_existing=False)
 a=np.asarray(im.pixels[:],dtype=np.float32).reshape(im.size[1],im.size[0],4)[:,:,:3];bpy.data.images.remove(im)
 return file,metrics(np.clip(a,0,1))
def refine(scene,obj,d,idx,shot,cam,result,initial_ev,context):
 state=dict(target_area={'wide':.07,'medium':.19,'close':.34}[shot['shot']],angle_offset=0,ev=initial_ev,samples=4)
 attempts=[];frame=(shot['start']+shot['end'])//2
 status='failed';failure=None
 try:
  for i in range(3):
   # 只改变镜头，不触碰主体；曝光/采样反馈保留原相机。
   if i and attempts[-1]['action'] in ('wider','closer','alternate_angle','accept'):
    result=direct(scene,[obj],d/f'v3-geometry-{idx}-{i}.json',context_points=context,intent='auto',target_area=state['target_area'],angle_offset=state['angle_offset'])
    cam=scene.camera;cam.name=f'V3 {idx:02d} {shot["shot"]} try{i}'
   row=dict(attempt=i,state=dict(state),camera=cam.name,geometry=result)
   # 数值曝光必须通过，才允许视觉模型评价。
   for j in range(3):
    file,m=trial(scene,cam,frame,d,f'v3-shot-{idx}-{i}-{j}',state)
    if acceptable(m):break
    state['ev']=adjust(m,state['ev'])
   row.update(image=file.name,metrics=m,actual_ev=float(scene.view_settings.exposure))
   if not acceptable(m):
    row.update(action='darker' if m['median']>.65 else 'brighter',accepted=False,reason='pixel quality rejected')
   else:
    v=review(file,d,f'{idx}-{shot["shot"]}',i);row.update(vision=v,action=v['result']['action'],accepted=v['accepted'])
   attempts.append(row)
   if row['accepted']:
    cam['v2_exposure']=float(scene.view_settings.exposure);status='verified';break
   if row['action'] in ('closer','wider'):
    state['target_area']=float(result['subject_median_screen_area'])
   state=revise(row['action'],state)
 except Exception as e:
  failure=str(e)
 finally:
  report=dict(status=status,shot=shot['shot'],attempts=attempts,failure=failure,scope='one representative rendered frame per attempt, subjective model plus geometric and pixel gates')
  (d/f'camera-v3-shot-{idx}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 if status!='verified':raise RuntimeError('视觉质检失败，阻止正式渲染: '+str(failure or shot['shot']))
 return cam,result,report
