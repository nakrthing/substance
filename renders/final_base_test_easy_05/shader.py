import bpy

mat = bpy.data.materials.new(name="RadiantMagentaPlasma")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (600, 0)

emission = nodes.new(type='ShaderNodeEmission')
emission.location = (350, 0)

tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-600, 0)

noise1 = nodes.new(type='ShaderNodeTexNoise')
noise1.location = (-350, 100)
noise1.inputs['Scale'].default_value = 3.5
noise1.inputs['Detail'].default_value = 8.0
noise1.inputs['Roughness'].default_value = 0.6
noise1.inputs['Distortion'].default_value = 1.8

noise2 = nodes.new(type='ShaderNodeTexNoise')
noise2.location = (-350, -150)
noise2.inputs['Scale'].default_value = 7.0
noise2.inputs['Detail'].default_value = 5.0
noise2.inputs['Roughness'].default_value = 0.5
noise2.inputs['Distortion'].default_value = 0.8

mix_fac = nodes.new(type='ShaderNodeMath')
mix_fac.operation = 'MULTIPLY'
mix_fac.location = (-120, 0)

ramp = nodes.new(type='ShaderNodeValToRGB')
ramp.location = (80, 120)
ramp.color_ramp.elements[0].position = 0.15
ramp.color_ramp.elements[0].color = (0.18, 0.0, 0.25, 1.0)
e1 = ramp.color_ramp.elements.new(0.45)
e1.color = (0.95, 0.02, 0.55, 1.0)
ramp.color_ramp.elements[2].position = 0.85
ramp.color_ramp.elements[2].color = (1.0, 0.65, 0.95, 1.0)

strength_mult = nodes.new(type='ShaderNodeMath')
strength_mult.operation = 'MULTIPLY_ADD'
strength_mult.location = (120, -120)
strength_mult.inputs[1].default_value = 22.0
strength_mult.inputs[2].default_value = 6.0

links.new(tex_coord.outputs['Object'], noise1.inputs['Vector'])
links.new(tex_coord.outputs['Object'], noise2.inputs['Vector'])
links.new(noise1.outputs['Fac'], mix_fac.inputs[0])
links.new(noise2.outputs['Fac'], mix_fac.inputs[1])
links.new(mix_fac.outputs['Value'], ramp.inputs['Fac'])
links.new(mix_fac.outputs['Value'], strength_mult.inputs[0])
links.new(ramp.outputs['Color'], emission.inputs['Color'])
links.new(strength_mult.outputs['Value'], emission.inputs['Strength'])
links.new(emission.outputs['Emission'], output.inputs['Surface'])

obj = bpy.data.objects['ShaderBall']
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
