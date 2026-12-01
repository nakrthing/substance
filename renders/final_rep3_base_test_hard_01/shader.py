import bpy

mat = bpy.data.materials.new(name="OxidizedBrassPorthole")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (800, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (500, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-800, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-600, 0)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

ao = nodes.new(type='ShaderNodeAmbientOcclusion')
ao.location = (-350, 300)
ao.samples = 16
ao.only_local = True
ao.inputs['Distance'].default_value = 0.25

ao_ramp = nodes.new(type='ShaderNodeValToRGB')
ao_ramp.location = (-100, 300)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.04, 0.025, 0.015, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.75
ao_ramp.color_ramp.elements[1].color = (0.68, 0.46, 0.16, 1.0)
links.new(ao.outputs['AO'], ao_ramp.inputs['Fac'])

noise_salt = nodes.new(type='ShaderNodeTexNoise')
noise_salt.location = (-350, 0)
noise_salt.inputs['Scale'].default_value = 12.0
noise_salt.inputs['Detail'].default_value = 8.0
noise_salt.inputs['Roughness'].default_value = 0.65
links.new(mapping.outputs['Vector'], noise_salt.inputs['Vector'])

salt_ramp = nodes.new(type='ShaderNodeValToRGB')
salt_ramp.location = (-100, 0)
salt_ramp.color_ramp.elements[0].position = 0.62
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.72
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_salt.outputs['Fac'], salt_ramp.inputs['Fac'])

color_mix = nodes.new(type='ShaderNodeMix')
color_mix.data_type = 'RGBA'
color_mix.location = (200, 200)
color_mix.inputs[7].default_value = (0.12, 0.58, 0.52, 1.0)
links.new(salt_ramp.outputs['Color'], color_mix.inputs[0])
links.new(ao_ramp.outputs['Color'], color_mix.inputs[6])
links.new(color_mix.outputs[2], bsdf.inputs['Base Color'])

metal_mix = nodes.new(type='ShaderNodeMix')
metal_mix.data_type = 'FLOAT'
metal_mix.location = (200, 0)
metal_mix.inputs[2].default_value = 1.0
metal_mix.inputs[3].default_value = 0.0
links.new(salt_ramp.outputs['Color'], metal_mix.inputs[0])
links.new(metal_mix.outputs[0], bsdf.inputs['Metallic'])

rough_ao = nodes.new(type='ShaderNodeValToRGB')
rough_ao.location = (-100, -220)
rough_ao.color_ramp.elements[0].position = 0.2
rough_ao.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1.0)
rough_ao.color_ramp.elements[1].position = 0.8
rough_ao.color_ramp.elements[1].color = (0.25, 0.25, 0.25, 1.0)
links.new(ao.outputs['AO'], rough_ao.inputs['Fac'])

rough_mix = nodes.new(type='ShaderNodeMix')
rough_mix.data_type = 'FLOAT'
rough_mix.location = (200, -180)
rough_mix.inputs[3].default_value = 0.88
links.new(salt_ramp.outputs['Color'], rough_mix.inputs[0])
links.new(rough_ao.outputs['Color'], rough_mix.inputs[2])
links.new(rough_mix.outputs[0], bsdf.inputs['Roughness'])

noise_pit = nodes.new(type='ShaderNodeTexNoise')
noise_pit.location = (-350, -420)
noise_pit.inputs['Scale'].default_value = 45.0
noise_pit.inputs['Detail'].default_value = 10.0
noise_pit.inputs['Roughness'].default_value = 0.7
links.new(mapping.outputs['Vector'], noise_pit.inputs['Vector'])

pit_ramp = nodes.new(type='ShaderNodeValToRGB')
pit_ramp.location = (-100, -420)
pit_ramp.color_ramp.elements[0].position = 0.35
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.5
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_pit.outputs['Fac'], pit_ramp.inputs['Fac'])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (200, -380)
bump.inputs['Strength'].default_value = 0.35
bump.inputs['Distance'].default_value = 0.01
links.new(pit_ramp.outputs['Color'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

obj = bpy.data.objects.get('ShaderBall')
if obj and obj.type == 'MESH':
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
