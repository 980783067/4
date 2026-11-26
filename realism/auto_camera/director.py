"""自主摄影师 V1：从已求解的物体运动挑选镜头，不修改物理运动。"""
import bpy, math, json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from statistics import median

def linear(obj):
 if obj.animation_data and obj.animation_data.action:
  for f in obj.animation_data.action.fcurves:
   for k in f.keyframe_points:k.interpolation='LINEAR'

def get_bounds(scene,targets,frame):
 scene.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get()
 return [o.matrix_world @ Vector(v) for target in targets for o in [target.evaluated_get(dg)] for v in o.bound_box]

def box(points):
 lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
 hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
 return (lo+hi)/2,hi-lo

def direct(scene,targets,report_path,context_points=(),intent='auto',target_area=None,angle_offset=0):
 if not targets or any(o.type!='MESH' for o in targets):raise ValueError('需要至少一个网格摄影主体')
 first,last=scene.frame_start,scene.frame_end
 if last-first>2400:raise ValueError('超过2400帧须分镜')
 frames=list(range(first,last+1));all_bounds=[get_bounds(scene,targets,f) for f in frames]
 centers=[box(b)[0] for b in all_bounds];center,span=box([p for b in all_bounds for p in b]+list(context_points))
 size=max(max(box(b)[1]) for b in all_bounds);travel=max((p-centers[0]).length for p in centers)
 sample_ids=sorted(set(round(i*(len(frames)-1)/12) for i in range(13)))
 cam=bpy.data.objects.new('AI 自主摄影机',bpy.data.cameras.new('AI 自动选镜'));scene.collection.objects.link(cam);scene.camera=cam
 cam.data.sensor_width=36;cam.data.sensor_fit='AUTO';cam.data.clip_start=max(.0001,size/1000);cam.data.clip_end=max(100,span.length*100)
 def look(loc,aim,lens):
  cam.location=loc;cam.rotation_euler=(aim-loc).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
  bpy.context.view_layer.update()
 def projection(pts):
  q=[world_to_camera_view(scene,cam,p) for p in pts]
  if min(p.z for p in q)<=cam.data.clip_start:return None
  return min(p.x for p in q),max(p.x for p in q),min(p.y for p in q),max(p.y for p in q)
 def smooth(i):
  # 对未来和历史轨迹做离线低通；只改变取景，不改变物体。
  radius=max(1,len(frames)//15)
  ps=centers[max(0,i-radius):min(len(frames),i+radius+1)]
  return sum(ps,Vector((0,0,0)))/len(ps)
 smoothed=[smooth(i) for i in range(len(frames))]
 def aimed(i,mode):
  return center if mode=='overview' else center*.65+smoothed[i]*.35
 def evaluate(mode,direction,lens,distance,ids,check_occlusion=True):
  margins=[];areas=[];occluded=0
  for i in ids:
   scene.frame_set(frames[i]);aim=aimed(i,mode);loc=aim+direction*distance
   look(loc,aim,lens)
   p=projection(all_bounds[i]+list(context_points));q=projection(all_bounds[i])
   if p is None or q is None:return None
   margin=min(p[0],1-p[1],p[2],1-p[3]);margins.append(margin)
   areas.append((q[1]-q[0])*(q[3]-q[2]))
   if check_occlusion:
    ray=centers[i]-loc
    hit,_,_,_,obj,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),loc,ray.normalized(),distance=max(0,ray.length-1e-5))
    if hit and obj.original not in targets:occluded+=1
  return dict(margin=min(margins),area=median(areas),occluded=occluded)
 # 从多种焦距、方位、俯角与镜头策略中自动挑选。
 candidates=[]
 modes=['overview','tracking'] if travel>size*.25 else ['overview']
 if intent in modes:modes=[intent]
 for mode in modes:
  for az in (25,65,115,155,205,295):
   for elev in (12,32):
    a,e=map(math.radians,(az+angle_offset,elev));direction=Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))
    for lens in (35,50,70):
     distance=max(size,span.length)*lens/25
     for _ in range(8):
      r=evaluate(mode,direction,lens,distance,sample_ids,False)
      if r and r['margin']>=.09:break
      distance*=1.28
     else:continue
     # 缩短距离找到最紧且安全的构图。
     for _ in range(12):
      rr=evaluate(mode,direction,lens,distance*.9,sample_ids,False)
      if not rr or rr['margin']<.09 or (target_area is not None and abs(rr['area']-target_area)>abs(r['area']-target_area) and rr['area']>target_area):break
      distance*=.9;r=rr
     r=evaluate(mode,direction,lens,distance,sample_ids)
     if r['occluded']:continue
     # 物理示范优先完整事件、避免过大运动；主体占比与边界留白权衡。
     score=(min(r['area'],.42) if target_area is None else -abs(r['area']-target_area))-.10*abs(r['margin']-.12)+(.015 if mode=='overview' else 0)-.001*abs(lens-50)
     candidates.append((score,mode,direction,lens,distance))
 if not candidates:raise RuntimeError('未找到可见且安全的摄影机')
 candidates.sort(key=lambda x:x[0],reverse=True)
 for score,mode,direction,lens,distance in candidates:
  r=evaluate(mode,direction,lens,distance,range(len(frames)))
  if r and r['margin']>=.06 and not r['occluded']:break
 else:raise RuntimeError('逐帧构图/遮挡验证失败')
 cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=8 if travel>size else 5.6
 for i,f in enumerate(frames):
  scene.frame_set(f);aim=aimed(i,mode);loc=aim+direction*distance;look(loc,aim,lens)
  cam.data.dof.focus_distance=(centers[i]-loc).dot((aim-loc).normalized())
  cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f);cam.data.dof.keyframe_insert('focus_distance',frame=f)
 linear(cam);linear(cam.data)
 # 对实际关键帧再检查，不以候选计算替代实际摄影机。
 min_margin=1;max_step=0;previous=None
 for i,f in enumerate(frames):
  scene.frame_set(f);bpy.context.view_layer.update();q=projection(all_bounds[i]+list(context_points))
  assert q is not None
  min_margin=min(min_margin,q[0],1-q[1],q[2],1-q[3])
  if previous is not None:max_step=max(max_step,(cam.location-previous).length)
  previous=cam.location.copy()
 assert min_margin>=.06
 scene.frame_set(first)
 report=dict(status='geometry_verified',strategy=mode,direction=list(direction),lens_mm=lens,aperture_f=cam.data.dof.aperture_fstop,candidate_count=len(candidates),verified_frames=len(frames),min_screen_margin=float(min_margin),subject_median_screen_area=r['area'],occluded_center_frames=r['occluded'],max_camera_step_m=max_step,subject_travel_m=travel,scope='geometric framing and center ray visibility; no aesthetic or full pixel visibility guarantee; exposure and motion blur unchanged')
 Path(report_path).write_text(json.dumps(report,ensure_ascii=False,indent=2));scene['auto_camera_report']=json.dumps(report,ensure_ascii=False)
 return report
