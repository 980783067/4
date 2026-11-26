"""Cantera 验收结果可视化；正式选题须提供新求解数据。"""
import json,pathlib,os,bpy
from realism_lib import material,cube,camera,area,hdri
ROOT=pathlib.Path(__file__).resolve().parents[1]
def build(scene,frames):
    source=pathlib.Path(os.environ.get('CONCAT_CANTERA_DATA',str(ROOT/'science_engines/tests/cantera/data.json')))
    d=json.loads(source.read_text());rows=d['frames']
    assert d['engine']=='Cantera' and rows
    hdri(scene,.45)
    base=material('实验台',(.045,.055,.065),.1,.5,0)
    cube('实验台',(0,0,-.08),(2.5,1.1,.12),base,.02)
    vals=[('温度 K',lambda r:r['temperature_K']/3000,(.95,.2,.035)),('CH4 摩尔分数',lambda r:r['mole_fractions']['CH4'],(.12,.5,.9)),('O2 摩尔分数',lambda r:r['mole_fractions']['O2'],(.2,.8,.45)),('CO2 摩尔分数',lambda r:r['mole_fractions']['CO2'],(.8,.5,.15)),('H2O 摩尔分数',lambda r:r['mole_fractions']['H2O'],(.2,.65,.8))]
    for i,(label,value,color) in enumerate(vals):
        m=material(label,color,.1,.3,0)
        x=(i-2)*.4
        o=cube(label,(x,0,.5),(.26,.28,1),m,.012)
        for f in range(1,frames+1):
            q=(f-1)*(len(rows)-1)/max(1,frames-1)
            j=int(q);a=q-j;k=min(j+1,len(rows)-1)
            z=max(.001,(1-a)*value(rows[j])+a*value(rows[k]))
            o.scale.z=z;o.location.z=z/2
            o.keyframe_insert('scale',frame=f);o.keyframe_insert('location',frame=f)
        # 直接在 Blender 中显示各量名称及单位；不把标量图误认为真实火焰。
        bpy.ops.object.text_add(location=(x-.13,-.26,.015))
        txt=bpy.context.object;txt.data.body=['T/3000 K','CH4','O2','CO2','H2O'][i];txt.data.size=.08;txt.data.materials.append(material('文字'+str(i),(.85,.85,.85),0,.5,0))
    area('主光',(0,-2,3),(0,0,.3),160,2);camera(scene,(1.4,-3,2.5),(0,0,.4),52,8)
    scene['physics_model']='Cantera homogeneous reactor; normalized temperature and mole fraction bars; not a spatial flame.'
    scene['data_source']=str(source)
