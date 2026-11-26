"""将 CalculiX 实际弹性位移映射到一轴拉伸模型；变形放大必须标注。"""
import bpy,pathlib,sys
from realism_lib import *
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'advanced'))
from import_data import read_elastic_report
def build(scene,frames):
 hdri(scene,.5);steel=brushed_metal()
 u=read_elastic_report(root/'advanced/tests/calculix/report.json')
 gain=10000.0
 # 1m 的有限元立方体，固定左端；真实位移约 4.76 微米。
 o=cube('线弹性试样（位移放大10000倍）',(.5,0,0),(1,1,1),steel,0)
 o.shape_key_add(name='未加载');k=o.shape_key_add(name='有限元结果（示意放大）')
 for v,base in zip(k.data,o.data.vertices):v.co.x+=u*gain*(base.co.x+.5)
 k.value=0;k.keyframe_insert('value',frame=1);k.value=1;k.keyframe_insert('value',frame=max(2,frames))
 area('柔光',(1,-2,3),(.5,0,0),150,2);camera(scene,(3,-4,2),(.5,0,0),50,8)
 scene['physics_model']='CalculiX one-element linear elastic traction; display displacement magnified 10000x, interpolated load.'
 scene['actual_displacement_m']=u;scene['visual_displacement_gain']=gain
