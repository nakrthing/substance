import bpy

# Create new material
mat_name = "PumiceStone"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (600, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (300, 0)
bsdf.inputs['IOR'].default_value = 1.48
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates (Object)
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-800, 0)

# Base Color: Multi-scale Noise -> ColorRamp (matte gray-tan)
noise_base = nodes.new(type='ShaderNodeTexNoise')
noise_base.location = (-500, 250)
noise_base.inputs['Scale'].default_value = 4.5
noise_base.inputs['Detail'].default_value = 6.0
noise_base.inputs['Roughness'].default_value = 0.65
links.new(tex_coord.outputs['Object'], noise_base.inputs['Vector'])

ramp_color = nodes.new(type='ShaderNodeValToRGB')
ramp_color.location = (-200, 250)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.28, 0.26, 0.24, 1.0)  # Dark gray-taupe
ramp_color.color_ramp.elements[1].position = 0.78
ramp_color.color_ramp.elements[1].color = (0.56, 0.53, 0.48, 1.0)  # Light warm gray-tan
links.new(noise_base.outputs['Fac'], ramp_color.inputs['Fac'])
links.new(ramp_color.outputs['Color'], bsdf.inputs['Base Color'])

# Pores & Surface: High-detail Noise (moderate Detail/Roughness) -> Bump & Roughness
noise_pores = nodes.new(type='ShaderNodeTexNoise')
noise_pores.location = (-500, -150)
noise_pores.inputs['Scale'].default_value = 35.0
noise_pores.inputs['Detail'].default_value = 8.0
noise_pores.inputs['Roughness'].default_value = 0.7
links.new(tex_coord.outputs['Object'], noise_pores.inputs['Vector'])

# Roughness: High matte roughness variation (0.75 - 0.98)
map_rough = nodes.new(type='ShaderNodeMapRange')
map_rough.location = (-200, 0)
map_rough.inputs['From Min'].default_value = 0.25
map_rough.inputs['From Max'].default_value = 0.75
map_rough.inputs['To Min'].default_value = 0.75
map_rough.inputs['To Max'].default_value = 0.98
links.new(noise_pores.outputs['Fac'], map_rough.inputs['Value'])
links.new(map_rough.outputs['Result'], bsdf.inputs['Roughness'])

# Bump: Pitting from pores
ramp_pores = nodes.new(type='ShaderNodeValToRGB')
ramp_pores.location = (-200, -250)
ramp_pores.color_ramp.elements[0].position = 0.35
ramp_pores.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_pores.color_ramp.elements[1].position = 0.65
ramp_pores.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_pores.outputs['Fac'], ramp_pores.inputs['Fac'])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (80, -250)
bump.inputs['Strength'].default_value = 0.75
bump.inputs['Distance'].default_value = 0.015
links.new(ramp_pores.outputs['Color'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
