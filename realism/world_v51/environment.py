"""V5.1 户外物理光照与程序化PBR材质；不宣称实测扫描材质。"""
import bpy,math
def daylight(scene,elevation=38,azimuth=135):
 w=bpy.data.worlds.new('地球大气 Nishita');scene.world=w;w.use_nodes=True
 n=w.node_tree.nodes;l=w.node_tree.links
 sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(elevation);sky.sun_rotation=math.radians(azimuth);sky.altitude=.05;sky.air_density=1;sky.dust_density=1;sky.ozone_density=1;sky.sun_disc=False
 bg=n.get('Background');bg.inputs['Strength'].default_value=.35;l.new(sky.outputs['Color'],bg.inputs['Color'])
 # 太阳直射与天空散射分开，关闭天空太阳盘以避免重复直射。
 bpy.ops.object.light_add(type='SUN');o=bpy.context.object;o.name='太阳直射';o.data.energy=2.5;o.data.angle=math.radians(.53)
 from mathutils import Vector
 e,a=math.radians(elevation),math.radians(azimuth)
 direction=Vector((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)))
 o.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
 scene['light_model']='Nishita sky + sun lamp; artistic exposure, not calibrated irradiance'
LIB={
 'rock':((.19,.17,.14),(.43,.40,.34),0,.79,38,.003,0,1.5),
 'soil':((.07,.037,.016),(.24,.145,.075),0,.91,90,.002,0,1.5),
 'wood':((.14,.065,.024),(.48,.27,.09),0,.48,12,.0008,0,1.47),
 'glass':((.96,.98,.98),(.96,.98,.98),0,.035,50,0,1,1.50),
 'water':((.98,.99,1),(.98,.99,1),0,.025,50,0,1,1.333),
 'steel':((.48,.50,.52),(.67,.69,.71),1,.23,180,.00003,0,1.5),
 'rubber':((.025,.027,.030),(.075,.078,.08),0,.58,110,.0002,0,1.5)}
def pbr(name):
 lo,hi,metal,rough,scale,bump,trans,ior=LIB[name]
 m=bpy.data.materials.new('V5.1 '+name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Transmission'].default_value=trans;p.inputs['IOR'].default_value=ior
 tex=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=4
 if name=='wood':
  mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(2,45,45);l.new(tex.outputs['Object'],mapping.inputs[0]);l.new(mapping.outputs['Vector'],noise.inputs['Vector'])
 else:l.new(tex.outputs['Object'],noise.inputs['Vector'])
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*lo,1);ramp.color_ramp.elements[1].color=(*hi,1);l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
 if bump:
  b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=bump;l.new(noise.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal'])
 return m
