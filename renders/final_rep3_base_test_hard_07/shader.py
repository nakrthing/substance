import bpy

mat = bpy.data.materials.new(name="Lichen_Limestone_Cliff")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-900, 0)

# Sedimentary limestone bands
mapping_bands = nodes.new(type='ShaderNodeMapping')
mapping_bands.location = (-650, 300)
mapping_bands.inputs['Scale'].default_value = (1.0, 1.0, 8.0)
links.new(tex_coord.outputs['Object'], mapping_bands.inputs['Vector'])

noise_bands = nodes.new(type='ShaderNodeTexNoise')
noise_bands.location = (-450, 300)
noise_bands.inputs['Scale'].default_value = 3.2
noise_bands.inputs['Detail'].default_value = 8.0
noise_bands.inputs['Roughness'].default_value = 0.6
links.new(mapping_bands.outputs['Vector'], noise_bands.inputs['Vector'])

ramp_limestone = nodes.new(type='ShaderNodeValToRGB')
ramp_limestone.location = (-200, 300)
ramp_limestone.color_ramp.elements[0].position = 0.25
ramp_limestone.color_ramp.elements[0].color = (0.48, 0.43, 0.35, 1.0)
ramp_limestone.color_ramp.elements[1].position = 0.75
ramp_limestone.color_ramp.elements[1].color = (0.76, 0.71, 0.60, 1.0)
elem_mid = ramp_limestone.color_ramp.elements.new(0.5)
elem_mid.color = (0.65, 0.59, 0.49, 1.0)
links.new(noise_bands.outputs['Fac'], ramp_limestone.inputs['Fac'])

# Lichen colony mask using Voronoi distorted by Noise
noise_distort = nodes.new(type='ShaderNodeTexNoise')
noise_distort.location = (-650, 0)
noise_distort.inputs['Scale'].default_value = 6.0
noise_distort.inputs['Detail'].default_value = 5.0
links.new(tex_coord.outputs['Object'], noise_distort.inputs['Vector'])

mix_vec = nodes.new(type='ShaderNodeMix')
mix_vec.data_type = 'VECTOR'
mix_vec.location = (-450, 0)
mix_vec.inputs[0].default_value = 0.18
links.new(tex_coord.outputs['Object'], mix_vec.inputs[4])
links.new(noise_distort.outputs['Color'], mix_vec.inputs[5])

voronoi_lichen = nodes.new(type='ShaderNodeTexVoronoi')
voronoi_lichen.location = (-250, 0)
voronoi_lichen.inputs['Scale'].default_value = 4.5
voronoi_lichen.inputs['Randomness'].default_value = 1.0
links.new(mix_vec.outputs[1], voronoi_lichen.inputs['Vector'])

ramp_mask = nodes.new(type='ShaderNodeValToRGB')
ramp_mask.location = (-50, 0)
ramp_mask.color_ramp.elements[0].position = 0.28
ramp_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ramp_mask.color_ramp.elements[1].position = 0.42
ramp_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi_lichen.outputs['Distance'], ramp_mask.inputs['Fac'])

# Powdery yellow-green lichen color
noise_lichen = nodes.new(type='ShaderNodeTexNoise')
noise_lichen.location = (-450, -250)
noise_lichen.inputs['Scale'].default_value = 28.0
noise_lichen.inputs['Detail'].default_value = 10.0
noise_lichen.inputs['Roughness'].default_value = 0.7
links.new(tex_coord.outputs['Object'], noise_lichen.inputs['Vector'])

ramp_lichen = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen.location = (-200, -250)
ramp_lichen.color_ramp.elements[0].position = 0.25
ramp_lichen.color_ramp.elements[0].color = (0.35, 0.44, 0.12, 1.0)
ramp_lichen.color_ramp.elements[1].position = 0.75
ramp_lichen.color_ramp.elements[1].color = (0.68, 0.74, 0.22, 1.0)
links.new(noise_lichen.outputs['Fac'], ramp_lichen.inputs['Fac'])

# Mix limestone and lichen colors
mix_color = nodes.new(type='ShaderNodeMix')
mix_color.data_type = 'RGBA'
mix_color.location = (250, 150)
links.new(ramp_mask.outputs['Color'], mix_color.inputs[0])
links.new(ramp_limestone.outputs['Color'], mix_color.inputs[6])
links.new(ramp_lichen.outputs['Color'], mix_color.inputs[7])
links.new(mix_color.outputs[2], bsdf.inputs['Base Color'])

# Roughness variation
mix_rough = nodes.new(type='ShaderNodeMix')
mix_rough.data_type = 'FLOAT'
mix_rough.location = (250, -50)
mix_rough.inputs[2].default_value = 0.80
mix_rough.inputs[3].default_value = 0.94
links.new(ramp_mask.outputs['Color'], mix_rough.inputs[0])
links.new(mix_rough.outputs[0], bsdf.inputs['Roughness'])

# Gritty multi-scale Bump
noise_coarse = nodes.new(type='ShaderNodeTexNoise')
noise_coarse.location = (-200, -500)
noise_coarse.inputs['Scale'].default_value = 4.5
noise_coarse.inputs['Detail'].default_value = 6.0
noise_coarse.inputs['Roughness'].default_value = 0.65
links.new(tex_coord.outputs['Object'], noise_coarse.inputs['Vector'])

noise_fine = nodes.new(type='ShaderNodeTexNoise')
noise_fine.location = (-200, -700)
noise_fine.inputs['Scale'].default_value = 48.0
noise_fine.inputs['Detail'].default_value = 12.0
noise_fine.inputs['Roughness'].default_value = 0.75
links.new(tex_coord.outputs['Object'], noise_fine.inputs['Vector'])

bump_coarse = nodes.new(type='ShaderNodeBump')
bump_coarse.location = (100, -500)
bump_coarse.inputs['Strength'].default_value = 0.35
bump_coarse.inputs['Distance'].default_value = 0.05
links.new(noise_coarse.outputs['Fac'], bump_coarse.inputs['Height'])

bump_fine = nodes.new(type='ShaderNodeBump')
bump_fine.location = (320, -500)
bump_fine.inputs['Strength'].default_value = 0.25
bump_fine.inputs['Distance'].default_value = 0.01
links.new(noise_fine.outputs['Fac'], bump_fine.inputs['Height'])
links.new(bump_coarse.outputs['Normal'], bump_fine.inputs['Normal'])
links.new(bump_fine.outputs['Normal'], bsdf.inputs['Normal'])

obj = bpy.data.objects['ShaderBall']
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
