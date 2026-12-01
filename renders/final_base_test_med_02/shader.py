import bpy

mat = bpy.data.materials.new(name="Weathered_Cinder_Block")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (600, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (300, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates & Mapping
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-900, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-700, 0)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

# Brick Texture (Cinder Block Layout)
brick = nodes.new(type='ShaderNodeTexBrick')
brick.location = (-400, 150)
brick.offset = 0.5
brick.squash = 1.0
brick.inputs['Color1'].default_value = (0.26, 0.27, 0.28, 1.0)
brick.inputs['Color2'].default_value = (0.19, 0.20, 0.21, 1.0)
brick.inputs['Mortar'].default_value = (0.04, 0.04, 0.045, 1.0)
brick.inputs['Scale'].default_value = 3.5
brick.inputs['Mortar Size'].default_value = 0.025
brick.inputs['Mortar Smooth'].default_value = 0.15
brick.inputs['Bias'].default_value = 0.0
brick.inputs['Brick Width'].default_value = 0.5
brick.inputs['Row Height'].default_value = 0.25
links.new(mapping.outputs['Vector'], brick.inputs['Vector'])

# Weathering Noise Texture
noise_weather = nodes.new(type='ShaderNodeTexNoise')
noise_weather.location = (-400, -200)
noise_weather.inputs['Scale'].default_value = 12.0
noise_weather.inputs['Detail'].default_value = 10.0
noise_weather.inputs['Roughness'].default_value = 0.72
links.new(mapping.outputs['Vector'], noise_weather.inputs['Vector'])

# ColorRamp for weathering blotches
ramp_weather = nodes.new(type='ShaderNodeValToRGB')
ramp_weather.location = (-150, -200)
ramp_weather.color_ramp.elements[0].position = 0.25
ramp_weather.color_ramp.elements[0].color = (0.45, 0.45, 0.45, 1.0)
ramp_weather.color_ramp.elements[1].position = 0.75
ramp_weather.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_weather.outputs['Fac'], ramp_weather.inputs['Fac'])

# Multiply Brick Color with Weathering
mix_color = nodes.new(type='ShaderNodeMix')
mix_color.data_type = 'RGBA'
mix_color.blend_type = 'MULTIPLY'
mix_color.location = (50, 150)
mix_color.inputs[0].default_value = 0.65
links.new(brick.outputs['Color'], mix_color.inputs[6])
links.new(ramp_weather.outputs['Color'], mix_color.inputs[7])
links.new(mix_color.outputs[2], bsdf.inputs['Base Color'])

# Roughness Variation
map_rough = nodes.new(type='ShaderNodeMapRange')
map_rough.location = (50, -100)
map_rough.inputs['From Min'].default_value = 0.0
map_rough.inputs['From Max'].default_value = 1.0
map_rough.inputs['To Min'].default_value = 0.78
map_rough.inputs['To Max'].default_value = 0.96
links.new(noise_weather.outputs['Fac'], map_rough.inputs['Value'])
links.new(map_rough.outputs['Result'], bsdf.inputs['Roughness'])

# Bump: Invert Brick Fac (so mortar is recessed) + Rough Stone Noise
invert_mortar = nodes.new(type='ShaderNodeMath')
invert_mortar.operation = 'SUBTRACT'
invert_mortar.location = (-150, -400)
invert_mortar.inputs[0].default_value = 1.0
links.new(brick.outputs['Fac'], invert_mortar.inputs[1])

scale_noise = nodes.new(type='ShaderNodeMath')
scale_noise.operation = 'MULTIPLY'
scale_noise.location = (-150, -550)
scale_noise.inputs[1].default_value = 0.35
links.new(noise_weather.outputs['Fac'], scale_noise.inputs[0])

combine_bump = nodes.new(type='ShaderNodeMath')
combine_bump.operation = 'ADD'
combine_bump.location = (50, -450)
links.new(invert_mortar.outputs['Value'], combine_bump.inputs[0])
links.new(scale_noise.outputs['Value'], combine_bump.inputs[1])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (180, -350)
bump.inputs['Strength'].default_value = 0.65
bump.inputs['Distance'].default_value = 0.02
links.new(combine_bump.outputs['Value'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
