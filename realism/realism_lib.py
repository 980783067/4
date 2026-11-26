"""Blender 3.6 公用写实工具：HDRI、真实PBR、镜头、Cycles配置。"""
import bpy, math, pathlib
from mathutils import Vector
ROOT=pathlib.Path(__file__).resolve().parent
def material(name,color,metal=0,rough=.45,micro=.04,texture=False):
 m=bpy.data.materials.new(name);m.use_nodes=True
 n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 coord=n.new('ShaderNodeTexCoord')
 if texture:
  for suffix,socket in [('diff','Base Color'),('metal','Metallic'),('rough','Roughness'),('nor_gl','Normal')]:
   f=ROOT/'assets/pbr'/f'metal_plate_{suffix}_1k.jpg'
   if not f.is_file():raise FileNotFoundError(f)
   t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(f),check_existing=True)
   if suffix!='diff':t.image.colorspace_settings.name='Non-Color'
   l.new(coord.outputs['UV'],t.inputs['Vector'])
   if suffix=='nor_gl':
    normal=n.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.35;l.new(t.outputs['Color'],normal.inputs['Color']);l.new(normal.outputs['Normal'],p.inputs[socket])
   else:l.new(t.outputs['Color'],p.inputs[socket])
 elif micro:
  noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=170;noise.inputs['Detail'].default_value=2
  l.new(coord.outputs['Generated'],noise.inputs['Vector'])
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.20;bump.inputs['Distance'].default_value=micro
  l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
 return m
def hdri(scene,strength=.6):
 world=bpy.data.worlds.new('真实摄影棚 HDRI');scene.world=world;world.use_nodes=True
 n=world.node_tree.nodes;l=world.node_tree.links
 env=n.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(ROOT/'assets/hdri/studio_small_03_1k.hdr'),check_existing=True)
 bg=n.get('Background');bg.inputs['Strength'].default_value=strength;l.new(env.outputs['Color'],bg.inputs['Color'])
def point_at(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def camera(scene,location,target,focal=55,aperture=5.6):
 bpy.ops.object.camera_add(location=location);c=bpy.context.object;scene.camera=c;c.data.lens=focal;c.data.sensor_width=36
 point_at(c,target);c.data.dof.use_dof=True;c.data.dof.focus_distance=(Vector(target)-c.location).length;c.data.dof.aperture_fstop=aperture
 return c
def area(name,location,target,power,size,color=(1,1,1)):
 bpy.ops.object.light_add(type='AREA',location=location);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.data.color=color;point_at(o,target);return o
def cube(name,loc,scale,mat,bevel=.02):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 if bevel:
  b=o.modifiers.new('真实边缘倒角','BEVEL');b.width=bevel;b.segments=3
  o.data.use_auto_smooth=True;o.modifiers.new('加权法线','WEIGHTED_NORMAL')
 return o
def configure(scene,w,h,samples,engine='CYCLES',motion=True):
 scene.render.engine=engine;scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
 scene.render.fps=30;scene.render.threads_mode='FIXED';scene.render.threads=2
 scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
 scene.view_settings.view_transform='Filmic';scene.view_settings.look='Medium High Contrast'
 if engine=='CYCLES':
  scene.cycles.device='CPU';scene.cycles.samples=samples;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.05
  scene.cycles.use_denoising=True;scene.cycles.max_bounces=6;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=3
 scene.render.use_motion_blur=motion
 scene.render.motion_blur_shutter=.5


def brushed_metal(name='镀镍拉丝铜盖'):
 m=material(name,(.52,.55,.57),.94,.32,0)
 n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 p.inputs['Anisotropic'].default_value=.35
 coord=n.new('ShaderNodeTexCoord');mapping=n.new('ShaderNodeMapping')
 mapping.inputs['Scale'].default_value=(5,650,65);l.new(coord.outputs['Generated'],mapping.inputs['Vector'])
 noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=2
 l.new(mapping.outputs['Vector'],noise.inputs['Vector'])
 r=n.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=.27;r.inputs['To Max'].default_value=.38
 l.new(noise.outputs['Fac'],r.inputs['Value']);l.new(r.outputs['Result'],p.inputs['Roughness'])
 b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.12;b.inputs['Distance'].default_value=.003
 l.new(noise.outputs['Fac'],b.inputs['Height']);l.new(b.outputs['Normal'],p.inputs['Normal'])
 return m
