import bpy

# Create or get material
mat_name = "LichenLimestoneCliff"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1000, 0)

# 1. Sedimentary Limestone Bands (Z-compressed Noise)
mapping_sed = nodes.new(type='ShaderNodeMapping')
mapping_sed.location = (-780, 250)
mapping_sed.inputs['Scale'].default_value = (1.2, 1.2, 7.5)
links.new(tex_coord.outputs['Object'], mapping_sed.inputs['Vector'])

noise_sed = nodes.new(type='ShaderNodeTexNoise')
noise_sed.location = (-560, 250)
noise_sed.inputs['Scale'].default_value = 3.2
noise_sed.inputs['Detail'].default_value = 8.0
noise_sed.inputs['Roughness'].default_value = 0.62
noise_sed.inputs['Distortion'].default_value = 0.35
links.new(mapping_sed.outputs['Vector'], noise_sed.inputs['Vector'])

ramp_sed = nodes.new(type='ShaderNodeValToRGB')
ramp_sed.location = (-320, 250)
ramp_sed.color_ramp.elements[0].position = 0.25
ramp_sed.color_ramp.elements[0].color = (0.48, 0.43, 0.35, 1.0)  # Darker beige-taupe band
e_mid = ramp_sed.color_ramp.elements.new(0.55)
e_mid.color = (0.68, 0.62, 0.51, 1.0)  # Warm pale beige
ramp_sed.color_ramp.elements[2].position = 0.82
ramp_sed.color_ramp.elements[2].color = (0.78, 0.73, 0.62, 1.0)  # Pale chalky limestone
links.new(noise_sed.outputs['Fac'], ramp_sed.inputs['Fac'])

# 2. Lichen Colonies Mask (Voronoi F1 + Noise distortion)
noise_warp = nodes.new(type='ShaderNodeTexNoise')
noise_warp.location = (-780, -150)
noise_warp.inputs['Scale'].default_value = 4.5
noise_warp.inputs['Detail'].default_value = 6.0
noise_warp.inputs['Roughness'].default_value = 0.65
links.new(tex_coord.outputs['Object'], noise_warp.inputs['Vector'])

mix_warp = nodes.new(type='ShaderNodeMix')
mix_warp.data_type = 'VECTOR'
mix_warp.location = (-580, -100)
mix_warp.inputs[0].default_value = 0.22  # Subtle organic distortion
links.new(tex_coord.outputs['Object'], mix_warp.inputs[4])  # Vector A
links.new(noise_warp.outputs['Color'], mix_warp.inputs[5])  # Vector B

voronoi_lichen = nodes.new(type='ShaderNodeTexVoronoi')
voronoi_lichen.location = (-380, -100)
voronoi_lichen.feature = 'F1'
voronoi_lichen.inputs['Scale'].default_value = 6.5
voronoi_lichen.inputs['Randomness'].default_value = 0.9
links.new(mix_warp.outputs[1], voronoi_lichen.inputs['Vector'])

ramp_lichen_mask = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen_mask.location = (-160, -100)
ramp_lichen_mask.color_ramp.elements[0].position = 0.28
ramp_lichen_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)  # Lichen colony core
ramp_lichen_mask.color_ramp.elements[1].position = 0.48
ramp_lichen_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)  # Bare limestone
links.new(voronoi_lichen.outputs['Distance'], ramp_lichen_mask.inputs['Fac'])

# Lichen internal color variation (powdery yellow-green)
noise_lichen_col = nodes.new(type='ShaderNodeTexNoise')
noise_lichen_col.location = (-380, -340)
noise_lichen_col.inputs['Scale'].default_value = 18.0
noise_lichen_col.inputs['Detail'].default_value = 8.0
links.new(tex_coord.outputs['Object'], noise_lichen_col.inputs['Vector'])

ramp_lichen_col = nodes.new(type='ShaderNodeValToRGB')
ramp_lichen_col.location = (-160, -340)
ramp_lichen_col.color_ramp.elements[0].position = 0.30
ramp_lichen_col.color_ramp.elements[0].color = (0.28, 0.36, 0.14, 1.0)  # Olive moss-green
ramp_lichen_col.color_ramp.elements[1].position = 0.72
ramp_lichen_col.color_ramp.elements[1].color = (0.56, 0.62, 0.22, 1.0)  # Powdery yellow-green
links.new(noise_lichen_col.outputs['Fac'], ramp_lichen_col.inputs['Fac'])

# Mix Limestone Base and Lichen Color
mix_base_color = nodes.new(type='ShaderNodeMix')
mix_base_color.data_type = 'RGBA'
mix_base_color.location = (220, 160)
links.new(ramp_lichen_mask.outputs['Color'], mix_base_color.inputs[0])
links.new(ramp_sed.outputs['Color'], mix_base_color.inputs[6])
links.new(ramp_lichen_col.outputs['Color'], mix_base_color.inputs[7])
links.new(mix_base_color.outputs[2], bsdf.inputs['Base Color'])

# 3. Non-uniform Roughness (gritty limestone vs. matte powdery lichen)
mix_roughness = nodes.new(type='ShaderNodeMix')
mix_roughness.data_type = 'FLOAT'
mix_roughness.location = (220, -40)
mix_roughness.inputs[2].default_value = 0.76  # Gritty limestone roughness
mix_roughness.inputs[3].default_value = 0.94  # Matte powdery lichen roughness
links.new(ramp_lichen_mask.outputs['Color'], mix_roughness.inputs[0])
links.new(mix_roughness.outputs[0], bsdf.inputs['Roughness'])

# 4. Multi-scale Bump (Macro sedimentary ridges + Micro grit)
noise_grit = nodes.new(type='ShaderNodeTexNoise')
noise_grit.location = (-380, -560)
noise_grit.inputs['Scale'].default_value = 38.0
noise_grit.inputs['Detail'].default_value = 12.0
noise_grit.inputs['Roughness'].default_value = 0.78
links.new(tex_coord.outputs['Object'], noise_grit.inputs['Vector'])

bump_macro = nodes.new(type='ShaderNodeBump')
bump_macro.location = (120, -320)
bump_macro.inputs['Strength'].default_value = 0.35
bump_macro.inputs['Distance'].default_value = 0.04
links.new(noise_sed.outputs['Fac'], bump_macro.inputs['Height'])

bump_micro = nodes.new(type='ShaderNodeBump')
bump_micro.location = (340, -320)
bump_micro.inputs['Strength'].default_value = 0.45
bump_micro.inputs['Distance'].default_value = 0.015
links.new(noise_grit.outputs['Fac'], bump_micro.inputs['Height'])
links.new(bump_macro.outputs['Normal'], bump_micro.inputs['Normal'])
links.new(bump_micro.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
