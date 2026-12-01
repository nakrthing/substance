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
mapping_bands.location = (-700, 250)
mapping_bands.inputs['Scale'].default_value = (1.0, 1.0, 5.5)
links.new(tex_coord.outputs['Object'], mapping_bands.inputs['Vector'])

noise_bands = nodes.new(type='ShaderNodeTexNoise')
noise_bands.location = (-500, 250)
noise_bands.inputs['Scale'].default_value = 2.5
noise_bands.inputs['Detail'].default_value = 8.0
noise_bands.inputs['Roughness'].default_value = 0.65
links.new(mapping_bands.outputs['Vector'], noise_bands.inputs['Vector'])

ramp_limestone = nodes.new(type='ShaderNodeValToRGB')
ramp_limestone.location = (-250, 250)
ramp_limestone.color_ramp.elements[0].position = 0.25
ramp_limestone.color_ramp.elements[0].color = (0.50, 0.45, 0.36, 1.0)
ramp_limestone.color_ramp.elements[1].position = 0.75
ramp_limestone.color_ramp.elements[1].color = (0.76, 0.70, 0.58, 1.0)
elem_mid = ramp_limestone.color_ramp.elements.new(0.5)
elem_mid.color = (0.64, 0.58, 0.47, 1.0)
links.new(noise_bands.outputs['Fac'], ramp_limestone.inputs['Fac'])

# Lichen colonies mask (Voronoi + Noise)
voronoi_lichen = nodes.new(type='ShaderNodeTexVoronoi')
voronoi_lichen.location = (-700, -100)
voronoi_lichen.feature = 'F1'
voronoi_lichen.inputs['Scale'].default_value = 5.5
links.new(tex_coord.outputs['Object'], voronoi_lichen.inputs['Vector'])

ramp_voronoi = nodes.new(type='ShaderNodeValToRGB')
ramp_voronoi.location = (-500, -100)
ramp_voronoi.color_ramp.elements[0].position = 0.0
ramp_voronoi.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ramp_voronoi.color_ramp.elements[1].position = 0.42
ramp_voronoi.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi_lichen.outputs['Distance'], ramp_voronoi.inputs['Fac'])

noise_lichen_mask = nodes.new(type='ShaderNodeTexNoise')
noise_lichen_mask.location = (-700, -320)
noise_lichen_mask.inputs['Scale'].default_value = 9.0
noise_lichen_mask.inputs['Detail'].default_value = 10.0
noise_lichen_mask.inputs['Roughness'].default_value = 0.75
links.new(tex_coord.outputs['Object'], noise_lichen_mask.inputs['Vector'])

math_mask = nodes.new(type='ShaderNodeMath')
math_mask.location = (-250, -150)
math_mask.operation = 'MULTIPLY'
links.new(ramp_voronoi.outputs['Color'], math_mask.inputs[0])
links.new(noise_lichen_mask.outputs['Fac'], math_mask.inputs[1])

ramp_lichen_mask = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen_mask.location = (-50, -150)
ramp_lichen_mask.color_ramp.elements[0].position = 0.28
ramp_lichen_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_lichen_mask.color_ramp.elements[1].position = 0.48
ramp_lichen_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(math_mask.outputs['Value'], ramp_lichen_mask.inputs['Fac'])

# Lichen color variation
noise_lichen_col = nodes.new(type='ShaderNodeTexNoise')
noise_lichen_col.location = (-500, -450)
noise_lichen_col.inputs['Scale'].default_value = 18.0
noise_lichen_col.inputs['Detail'].default_value = 6.0
links.new(tex_coord.outputs['Object'], noise_lichen_col.inputs['Vector'])

ramp_lichen_col = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen_col.location = (-250, -450)
ramp_lichen_col.color_ramp.elements[0].position = 0.3
ramp_lichen_col.color_ramp.elements[0].color = (0.35, 0.44, 0.14, 1.0)
ramp_lichen_col.color_ramp.elements[1].position = 0.75
ramp_lichen_col.color_ramp.elements[1].color = (0.60, 0.65, 0.24, 1.0)
links.new(noise_lichen_col.outputs['Fac'], ramp_lichen_col.inputs['Fac'])

# Mix Base Color
mix_color = nodes.new(type='ShaderNodeMix')
mix_color.data_type = 'RGBA'
mix_color.location = (250, 150)
links.new(ramp_lichen_mask.outputs['Color'], mix_color.inputs[0])
links.new(ramp_limestone.outputs['Color'], mix_color.inputs[6])
links.new(ramp_lichen_col.outputs['Color'], mix_color.inputs[7])
links.new(mix_color.outputs[2], bsdf.inputs['Base Color'])

# Mix Roughness
mix_rough = nodes.new(type='ShaderNodeMix')
mix_rough.data_type = 'FLOAT'
mix_rough.location = (250, -50)
mix_rough.inputs[2].default_value = 0.80
mix_rough.inputs[3].default_value = 0.96
links.new(ramp_lichen_mask.outputs['Color'], mix_rough.inputs[0])
links.new(mix_rough.outputs[0], bsdf.inputs['Roughness'])

# Gritty multi-scale Bump
noise_grit = nodes.new(type='ShaderNodeTexNoise')
noise_grit.location = (-250, -680)
noise_grit.inputs['Scale'].default_value = 45.0
noise_grit.inputs['Detail'].default_value = 12.0
noise_grit.inputs['Roughness'].default_value = 0.82
links.new(tex_coord.outputs['Object'], noise_grit.inputs['Vector'])

bump_macro = nodes.new(type='ShaderNodeBump')
bump_macro.location = (150, -350)
bump_macro.inputs['Strength'].default_value = 0.35
bump_macro.inputs['Distance'].default_value = 0.04
links.new(noise_bands.outputs['Fac'], bump_macro.inputs['Height'])

bump_micro = nodes.new(type='ShaderNodeBump')
bump_micro.location = (350, -350)
bump_micro.inputs['Strength'].default_value = 0.45
bump_micro.inputs['Distance'].default_value = 0.015
links.new(noise_grit.outputs['Fac'], bump_micro.inputs['Height'])
links.new(bump_macro.outputs['Normal'], bump_micro.inputs['Normal'])
links.new(bump_micro.outputs['Normal'], bsdf.inputs['Normal'])

obj = bpy.data.objects.get('ShaderBall')
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
