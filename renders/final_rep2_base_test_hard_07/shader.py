import bpy

mat = bpy.data.materials.new(name="LichenLimestone")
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
tex_coord.location = (-1000, 0)

# Sedimentary Noise bands
mapping_sed = nodes.new(type='ShaderNodeMapping')
mapping_sed.location = (-800, 300)
mapping_sed.inputs['Scale'].default_value = (1.0, 1.0, 6.0)
links.new(tex_coord.outputs['Object'], mapping_sed.inputs['Vector'])

noise_sed = nodes.new(type='ShaderNodeTexNoise')
noise_sed.location = (-600, 300)
noise_sed.inputs['Scale'].default_value = 2.5
noise_sed.inputs['Detail'].default_value = 8.0
noise_sed.inputs['Roughness'].default_value = 0.65
links.new(mapping_sed.outputs['Vector'], noise_sed.inputs['Vector'])

ramp_sed = nodes.new(type='ShaderNodeValToRGB')
ramp_sed.location = (-350, 300)
ramp_sed.color_ramp.elements[0].position = 0.2
ramp_sed.color_ramp.elements[0].color = (0.45, 0.39, 0.31, 1.0)
e_mid = ramp_sed.color_ramp.elements.new(0.5)
e_mid.color = (0.62, 0.56, 0.46, 1.0)
ramp_sed.color_ramp.elements[2].position = 0.82
ramp_sed.color_ramp.elements[2].color = (0.72, 0.67, 0.57, 1.0)
links.new(noise_sed.outputs['Fac'], ramp_sed.inputs['Fac'])

# Lichen Voronoi mask
voronoi_lichen = nodes.new(type='ShaderNodeTexVoronoi')
voronoi_lichen.location = (-600, 0)
voronoi_lichen.feature = 'F1'
voronoi_lichen.distance = 'EUCLIDEAN'
voronoi_lichen.inputs['Scale'].default_value = 6.5
links.new(tex_coord.outputs['Object'], voronoi_lichen.inputs['Vector'])

ramp_lichen_mask = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen_mask.location = (-350, 0)
ramp_lichen_mask.color_ramp.elements[0].position = 0.05
ramp_lichen_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ramp_lichen_mask.color_ramp.elements[1].position = 0.38
ramp_lichen_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi_lichen.outputs['Distance'], ramp_lichen_mask.inputs['Fac'])

# Lichen powdery yellow-green color
noise_lichen_col = nodes.new(type='ShaderNodeTexNoise')
noise_lichen_col.location = (-600, -250)
noise_lichen_col.inputs['Scale'].default_value = 18.0
noise_lichen_col.inputs['Detail'].default_value = 10.0
noise_lichen_col.inputs['Roughness'].default_value = 0.7
links.new(tex_coord.outputs['Object'], noise_lichen_col.inputs['Vector'])

ramp_lichen_col = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen_col.location = (-350, -250)
ramp_lichen_col.color_ramp.elements[0].position = 0.25
ramp_lichen_col.color_ramp.elements[0].color = (0.28, 0.34, 0.10, 1.0)
e_l_mid = ramp_lichen_col.color_ramp.elements.new(0.55)
e_l_mid.color = (0.48, 0.54, 0.16, 1.0)
ramp_lichen_col.color_ramp.elements[2].position = 0.85
ramp_lichen_col.color_ramp.elements[2].color = (0.62, 0.66, 0.28, 1.0)
links.new(noise_lichen_col.outputs['Fac'], ramp_lichen_col.inputs['Fac'])

# Mix limestone and lichen color
mix_color = nodes.new(type='ShaderNodeMix')
mix_color.location = (50, 200)
mix_color.data_type = 'RGBA'
links.new(ramp_lichen_mask.outputs['Color'], mix_color.inputs[0])
links.new(ramp_sed.outputs['Color'], mix_color.inputs[6])
links.new(ramp_lichen_col.outputs['Color'], mix_color.inputs[7])
links.new(mix_color.outputs[2], bsdf.inputs['Base Color'])

# Roughness variation
mix_rough = nodes.new(type='ShaderNodeMix')
mix_rough.location = (50, 0)
mix_rough.data_type = 'FLOAT'
mix_rough.inputs[2].default_value = 0.82
mix_rough.inputs[3].default_value = 0.96
links.new(ramp_lichen_mask.outputs['Color'], mix_rough.inputs[0])
links.new(mix_rough.outputs[0], bsdf.inputs['Roughness'])

# Gritty multi-scale Bump
noise_grit_med = nodes.new(type='ShaderNodeTexNoise')
noise_grit_med.location = (-600, -500)
noise_grit_med.inputs['Scale'].default_value = 25.0
noise_grit_med.inputs['Detail'].default_value = 12.0
noise_grit_med.inputs['Roughness'].default_value = 0.75
links.new(tex_coord.outputs['Object'], noise_grit_med.inputs['Vector'])

noise_grit_fine = nodes.new(type='ShaderNodeTexNoise')
noise_grit_fine.location = (-600, -720)
noise_grit_fine.inputs['Scale'].default_value = 80.0
noise_grit_fine.inputs['Detail'].default_value = 12.0
noise_grit_fine.inputs['Roughness'].default_value = 0.8
links.new(tex_coord.outputs['Object'], noise_grit_fine.inputs['Vector'])

bump_coarse = nodes.new(type='ShaderNodeBump')
bump_coarse.location = (-100, -400)
bump_coarse.inputs['Strength'].default_value = 0.35
bump_coarse.inputs['Distance'].default_value = 0.05
links.new(noise_sed.outputs['Fac'], bump_coarse.inputs['Height'])

bump_med = nodes.new(type='ShaderNodeBump')
bump_med.location = (120, -400)
bump_med.inputs['Strength'].default_value = 0.25
bump_med.inputs['Distance'].default_value = 0.02
links.new(noise_grit_med.outputs['Fac'], bump_med.inputs['Height'])
links.new(bump_coarse.outputs['Normal'], bump_med.inputs['Normal'])

bump_fine = nodes.new(type='ShaderNodeBump')
bump_fine.location = (340, -400)
bump_fine.inputs['Strength'].default_value = 0.15
bump_fine.inputs['Distance'].default_value = 0.005
links.new(noise_grit_fine.outputs['Fac'], bump_fine.inputs['Height'])
links.new(bump_med.outputs['Normal'], bump_fine.inputs['Normal'])
links.new(bump_fine.outputs['Normal'], bsdf.inputs['Normal'])

obj = bpy.data.objects['ShaderBall']
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
