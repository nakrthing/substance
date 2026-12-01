import bpy

mat = bpy.data.materials.new(name="SatinAnodizedChampagneTitanium")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output_node = nodes.new(type='ShaderNodeOutputMaterial')
output_node.location = (600, 0)

principled = nodes.new(type='ShaderNodeBsdfPrincipled')
principled.location = (300, 0)
principled.inputs['Metallic'].default_value = 1.0

tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-600, 0)

noise_color = nodes.new(type='ShaderNodeTexNoise')
noise_color.location = (-350, 150)
noise_color.inputs['Scale'].default_value = 120.0
noise_color.inputs['Detail'].default_value = 8.0
noise_color.inputs['Roughness'].default_value = 0.6

color_ramp = nodes.new(type='ShaderNodeValToRGB')
color_ramp.location = (-50, 150)
color_ramp.color_ramp.elements[0].position = 0.3
color_ramp.color_ramp.elements[0].color = (0.73, 0.68, 0.60, 1.0)
color_ramp.color_ramp.elements[1].position = 0.7
color_ramp.color_ramp.elements[1].color = (0.79, 0.74, 0.66, 1.0)

noise_rough = nodes.new(type='ShaderNodeTexNoise')
noise_rough.location = (-350, -100)
noise_rough.inputs['Scale'].default_value = 250.0
noise_rough.inputs['Detail'].default_value = 6.0
noise_rough.inputs['Roughness'].default_value = 0.55

rough_ramp = nodes.new(type='ShaderNodeValToRGB')
rough_ramp.location = (-50, -100)
rough_ramp.color_ramp.elements[0].position = 0.25
rough_ramp.color_ramp.elements[0].color = (0.25, 0.25, 0.25, 1.0)
rough_ramp.color_ramp.elements[1].position = 0.75
rough_ramp.color_ramp.elements[1].color = (0.31, 0.31, 0.31, 1.0)

bump = nodes.new(type='ShaderNodeBump')
bump.location = (50, -320)
bump.inputs['Strength'].default_value = 0.02
bump.inputs['Distance'].default_value = 0.001

links.new(tex_coord.outputs['Object'], noise_color.inputs['Vector'])
links.new(noise_color.outputs['Fac'], color_ramp.inputs['Fac'])
links.new(color_ramp.outputs['Color'], principled.inputs['Base Color'])

links.new(tex_coord.outputs['Object'], noise_rough.inputs['Vector'])
links.new(noise_rough.outputs['Fac'], rough_ramp.inputs['Fac'])
links.new(rough_ramp.outputs['Color'], principled.inputs['Roughness'])

links.new(noise_rough.outputs['Fac'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], principled.inputs['Normal'])

links.new(principled.outputs['BSDF'], output_node.inputs['Surface'])

obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
