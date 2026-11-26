"""Geometry Nodes 程序化散热器鳍片：实际节点实例化，尺寸为示例。"""
import bpy
from realism_lib import *
def build(scene,frames):
 hdri(scene,.5);steel=brushed_metal()
 cube('散热器底板',(0,0,.05),(1.12,.65,.10),steel,.015)
 bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0));o=bpy.context.object;o.name='参数化散热鳍片'
 m=o.modifiers.new('Geometry Nodes 结构生成','NODES');g=bpy.data.node_groups.new('参数化鳍片','GeometryNodeTree');m.node_group=g
 g.inputs.new('NodeSocketGeometry','Geometry');g.outputs.new('NodeSocketGeometry','Geometry')
 n=g.nodes;l=g.links;out=n.new('NodeGroupOutput')
 line=n.new('GeometryNodeMeshLine');line.inputs['Count'].default_value=12;line.inputs['Start Location'].default_value=(-.495,0,.28);line.inputs['Offset'].default_value=(.09,0,0)
 mesh=n.new('GeometryNodeMeshCube');mesh.inputs['Size'].default_value=(.035,.60,.36)
 inst=n.new('GeometryNodeInstanceOnPoints');l.new(line.outputs['Mesh'],inst.inputs['Points']);l.new(mesh.outputs['Mesh'],inst.inputs['Instance'])
 realize=n.new('GeometryNodeRealizeInstances');l.new(inst.outputs['Instances'],realize.inputs['Geometry'])
 mat=n.new('GeometryNodeSetMaterial');mat.inputs['Material'].default_value=steel;l.new(realize.outputs['Geometry'],mat.inputs['Geometry']);l.new(mat.outputs['Geometry'],out.inputs['Geometry'])
 area('柔光',(1,-2,3),(0,0,.2),100,2);camera(scene,(1.4,-2,1.5),(0,0,.2),55,8)
 scene['physics_model']='Geometry Nodes procedural structure, not a heat-transfer solver.'
def measure(scene,frames):
 e=bpy.data.objects['参数化散热鳍片'].evaluated_get(bpy.context.evaluated_depsgraph_get());return [[1,len(e.data.vertices),len(e.data.polygons)]]
