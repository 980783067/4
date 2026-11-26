"""在真实求解场景上验证全源帧取景，并执行限次试拍；不改动物理对象。"""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'realism'))
from auto_camera.exposure import metrics,acceptable,adjust
from auto_camera.vision import review
import numpy as np
cfg=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text());d=Path(cfg['out'])
j=json.loads(Path(cfg['manifest']).read_text());s=bpy.context.scene
r=dict(status='failed',spec=cfg['spec'],engine=j['engine'],kind=j['kind'],attempts=[])
def save():
    (d/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
def points(obj,dg):
    o=obj.evaluated_get(dg)
    return [o.matrix_world@Vector(v) for v in o.bound_box]
def selected(o):
    n=o.name
    if o.type not in ('MESH','FONT') or o.hide_render:return False
    if j['kind']!='native_scene':return n!='Studio floor'
    if 'solver sample' in n:return True
    return n in ('钢球','求解器驱动物体','斜坡0','斜坡1','碰撞球','固定梁','散热器底板','参数化散热鳍片')
try:
    first,last=s.frame_start,s.frame_end
    if last-first>2400:raise ValueError('单镜头源帧超过2400')
    # 已通过严格 V3 多镜头审查的工况保留原事件摄影和时间映射。
    prior=j.get('checks',{}).get('camera_v2')
    if prior:
        if prior.get('status')!='verified' or not prior.get('vision_required') or prior.get('vision_status')!='verified':raise RuntimeError('原V3事件摄影未通过，不允许降级')
        r.update(status='verified',strategy='existing_event_v3',verified_frames=sum(x['geometry']['verified_frames'] for x in prior['shots']),camera_v2=prior)
    else:
        original=s.camera
        if original is None:raise ValueError('缺少基础相机')
        old=(s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.cycles.samples,s.render.filepath,s.view_settings.exposure)
        s.render.resolution_x=180;s.render.resolution_y=320;s.render.resolution_percentage=100
        bounds=[];names=set()
        for f in range(first,last+1):
            s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
            objs=[o for o in s.objects if selected(o)]
            if not objs:raise ValueError('未识别科学主体')
            names.update(o.name for o in objs);bounds.append([p for o in objs for p in points(o,dg)])
        allp=[p for b in bounds for p in b]
        lo=Vector(tuple(min(p[i] for p in allp) for i in range(3)));hi=Vector(tuple(max(p[i] for p in allp) for i in range(3)))
        center=(lo+hi)/2;extent=max((hi-lo).length,.001)
        centers=[];local_extents=[]
        for b in bounds:
            a=Vector(tuple(min(v[i] for v in b) for i in range(3)));z=Vector(tuple(max(v[i] for v in b) for i in range(3)))
            centers.append((a+z)/2);local_extents.append(max((z-a).length,.001))
        # 对自由落体使用连续跟拍；完整事件仍来自未经修改的源轨迹。
        tracking=j['kind']=='native_scene' and names=={'钢球'}
        if tracking:extent=max(local_extents)
        s.frame_set(first)
        direction=original.matrix_world.to_quaternion()@Vector((0,0,1))
        cam=original.copy();cam.data=original.data.copy();s.collection.objects.link(cam);cam.name='Unified science camera';cam.animation_data_clear();cam.data.animation_data_clear();cam.data.dof.use_dof=False
        # 科学显示标签朝向原摄影机，因此默认保持原观察方向，仅自适应距离/取景。
        s.camera=cam
        for m in list(s.timeline_markers):
            if m.camera:s.timeline_markers.remove(m)
        def configure_camera(scale,angle,frame=None):
            from mathutils import Quaternion
            direct=Quaternion((0,0,1),angle)@direction
            aim=centers[(frame if frame is not None else (first+last)//2)-first] if tracking else center
            cam.location=aim+direct*extent*2.5*scale
            cam.rotation_euler=(-direct).to_track_quat('-Z','Y').to_euler()
            if cam.data.type=='ORTHO':cam.data.ortho_scale=extent*scale
            cam.data.clip_end=max(100.,extent*100);cam.data.clip_start=max(.00001,extent/10000)
            bpy.context.view_layer.update()
        def margin(scale,angle):
            worst=1.
            for f,b in enumerate(bounds,first):
                s.frame_set(f);configure_camera(scale,angle,f);bpy.context.view_layer.update()
                q=[world_to_camera_view(s,cam,p) for p in b]
                if min(p.z for p in q)<=cam.data.clip_start:return -1.
                worst=min(worst,min(min(p.x,1-p.x,p.y,1-p.y) for p in q))
            return float(worst)
        scale=1.;angle=0.;ev=old[-1];samples=8;target_margin=.12
        for i in range(3):
            for _ in range(18):
                configure_camera(scale,angle);m=margin(scale,angle)
                if m>=.075:break
                scale*=1.2
            else:raise RuntimeError('无法完整取景')
            # 尝试缩小留白，但不得裁掉任何源帧主体。
            for _ in range(12):
                if m<=target_margin:break
                configure_camera(scale*.93,angle);mm=margin(scale*.93,angle)
                if mm<.075:configure_camera(scale,angle);break
                scale*=.93;m=mm
            s.frame_set((first+last)//2);configure_camera(scale,angle,(first+last)//2);s.cycles.samples=samples
            for k in range(3):
                s.view_settings.exposure=ev
                p=d/f'trial-{i}-{k}.png';s.render.filepath=str(p);bpy.ops.render.render(write_still=True)
                im=bpy.data.images.load(str(p),check_existing=False);a=np.asarray(im.pixels[:],dtype=np.float32).reshape(im.size[1],im.size[0],4)[:,:,:3];bpy.data.images.remove(im)
                px=metrics(np.clip(a,0,1))
                if acceptable(px):break
                ev=adjust(px,ev)
            row=dict(attempt=i,margin=m,scale=scale,exposure=float(s.view_settings.exposure),pixels=px,image=p.name)
            r['attempts'].append(row);save()
            if not acceptable(px):continue
            typ='solver-data visualization; assess clarity and truthful illustrative style, not resemblance to a real photographed phenomenon' if j['kind']!='native_scene' else 'physical solver geometry; realistic scientific reconstruction'
            v=review(p,d,'unified-'+typ,i,context=typ);row['vision']=v;save()
            if v['accepted']:
                cam['v2_exposure']=float(s.view_settings.exposure)
                r.update(status='verified',strategy='adaptive_tracking' if tracking else 'adaptive_full_source_framing',verified_frames=len(bounds),min_screen_margin=m,targets=sorted(names),scope='source-frame bounding-box coverage and representative image review; no full pixel visibility or scientific accuracy claim')
                break
            action=v['result']['action']
            if action=='wider':scale*=1.25;target_margin=min(.30,target_margin+.08)
            elif action=='closer':scale*=.85;target_margin=max(.075,target_margin-.04)
            elif action=='alternate_angle' and j['kind']=='native_scene':angle+=math.radians(25)
            elif action=='brighter':ev=min(3,ev+.5)
            elif action=='darker':ev=max(-3,ev-.5)
            else:samples=min(32,samples*2)
        if r['status']!='verified':raise RuntimeError('自动摄影三轮未获批准')
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.cycles.samples,s.render.filepath,s.view_settings.exposure=old
        if tracking:
            for f in range(first,last+1):
                s.frame_set(f);configure_camera(scale,angle,f);cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
            for fc in cam.animation_data.action.fcurves:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
        s.frame_set(first);s.camera=cam
    bpy.ops.wm.save_as_mainfile(filepath=str(d/'directed.blend'))
    r['scene_sha256']=hashlib.sha256((d/'directed.blend').read_bytes()).hexdigest()
except Exception as e:
    r.update(status='failed',error=str(e));raise
finally:save()
