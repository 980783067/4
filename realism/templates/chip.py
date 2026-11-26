"""写实风格 CPU 封装样片（示意模型，非任何真实型号复刻）。"""
import bpy,math
from realism_lib import *
def build(scene,frames):
 hdri(scene)
 board=material('PCB阻焊层',(.025,.13,.075),.1,.31,.01)
 copper=material('金铜触点',(.65,.35,.09),.92,.26,.005)
 ceramic=material('黑色封装',(.035,.039,.045),.1,.39,.015)
 steel=brushed_metal()
 scan=material('扫描PBR工业金属',(.6,.6,.6),.85,.32,texture=True)
 silver=material('焊锡',(.47,.5,.54),.88,.28,.004)
 floor=material('深灰摄影台',(.045,.05,.055),.1,.45,.03)
 cube('摄影台',(0,0,-.31),(15,15,.3),floor,.04)
 cube('工业金属样品',(3.9,1.9,-.075),(1.2,1.2,.12),scan,.02)
 cube('PCB基板',(0,0,0),(5.5,4.5,.27),board,.055)
 cube('CPU载板',(0,0,.23),(3.1,3.1,.25),ceramic,.06)
 cube('金属顶盖',(0,0,.56),(2.65,2.65,.42),steel,.09)
 for side in (-1,1):
  for i in range(15):
   x=(i-7)*.19
   cube('镀金触点',(x,side*1.64,.155),(.105,.25,.035),copper,.009)
   cube('镀金触点',(side*1.64,x,.155),(.25,.105,.035),copper,.009)
   if i%2==0:
    cube('走线',(x,side*1.98,.14),(.035,.55,.016),copper,.003)
  for i in range(6):
   x=(i-2.5)*.55
   cube('贴片元件',(side*2.05,x,.24),(.31,.19,.16),ceramic,.025)
   cube('焊点',(side*2.05,x+.12,.18),(.29,.065,.055),silver,.014)
 area('主柔光箱',(1,-4,7),(0,0,.2),500,5,(1,.92,.8))
 area('轮廓灯',(-4,3,4),(0,0,.2),370,3,(.73,.84,1))
 c=camera(scene,(5.7,-6.7,5.6),(0,0,.3),55,5.6)
 c.keyframe_insert('location',frame=1);c.keyframe_insert('rotation_euler',frame=1);c.data.dof.keyframe_insert('focus_distance',frame=1)
 c.location=(5.1,-6.2,5.3);point_at(c,(0,0,.3));c.data.dof.focus_distance=(Vector((0,0,.3))-c.location).length;c.data.dof.keyframe_insert('focus_distance',frame=max(2,frames))
 c.keyframe_insert('location',frame=max(2,frames));c.keyframe_insert('rotation_euler',frame=max(2,frames))
