import bpy

# Clear or create material
mat_name = "WetTerracottaRoofTiles"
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
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
bsdf.inputs['IOR'].default_value = 1.52
bsdf.inputs['Coat Roughness'].default_value = 0.02
bsdf.inputs['Coat IOR'].default_value = 1.333
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates & Mapping
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1200, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-1000, 100)
mapping.inputs['Scale'].default_value = (2.0, 2.0, 2.0)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

# Clean Brick Texture for Mediterranean roof tile rows
brick = nodes.new(type='ShaderNodeTexBrick')
brick.location = (-500, 200)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs['Scale'].default_value = 3.2
brick.inputs['Mortar Size'].default_value = 0.025
brick.inputs['Mortar Smooth'].default_value = 0.15
brick.inputs['Bias'].default_value = 0.0
brick.inputs['Brick Width'].default_value = 0.35
brick.inputs['Row Height'].default_value = 0.55
brick.inputs['Color1'].default_value = (0.68, 0.19, 0.05, 1.0)
brick.inputs['Color2'].default_value = (0.42, 0.10, 0.03, 1.0)
brick.inputs['Mortar'].default_value = (0.06, 0.03, 0.02, 1.0)
links.new(mapping.outputs['Vector'], brick.inputs['Vector'])

# Wave Texture for curved barrel-tile profile in Bump
barrel_wave = nodes.new(type='ShaderNodeTexWave')
barrel_wave.location = (-500, -50)
barrel_wave.wave_type = 'BANDS'
barrel_wave.bands_direction = 'X'
barrel_wave.wave_profile = 'SIN'
barrel_wave.inputs['Scale'].default_value = 4.6
barrel_wave.inputs['Distortion'].default_value = 0.0
barrel_wave.inputs['Detail'].default_value = 0.0
links.new(mapping.outputs['Vector'], barrel_wave.inputs['Vector'])

# Warm orange-red clay color variation Noise + ColorRamp
clay_noise = nodes.new(type='ShaderNodeTexNoise')
clay_noise.location = (-500, -300)
clay_noise.inputs['Scale'].default_value = 6.5
clay_noise.inputs['Detail'].default_value = 8.0
clay_noise.inputs['Roughness'].default_value = 0.6
links.new(mapping.outputs['Vector'], clay_noise.inputs['Vector'])

clay_ramp = nodes.new(type='ShaderNodeValToRGB')
clay_ramp.location = (-250, -300)
clay_ramp.color_ramp.elements[0].position = 0.25
clay_ramp.color_ramp.elements[0].color = (0.24, 0.05, 0.015, 1.0)
elem_mid = clay_ramp.color_ramp.elements.new(0.55)
elem_mid.color = (0.65, 0.18, 0.04, 1.0)
clay_ramp.color_ramp.elements[2].position = 0.82
clay_ramp.color_ramp.elements[2].color = (0.88, 0.30, 0.07, 1.0)
links.new(clay_noise.outputs['Fac'], clay_ramp.inputs['Fac'])

# Blend Brick color with Clay variation
color_mix = nodes.new(type='ShaderNodeMix')
color_mix.location = (20, 150)
color_mix.data_type = 'RGBA'
color_mix.blend_type = 'MIX'
color_mix.inputs['Factor'].default_value = 0.6
links.new(brick.outputs['Color'], color_mix.inputs[6])
links.new(clay_ramp.outputs['Color'], color_mix.inputs[7])

# Ambient Occlusion for dark damp grime under overlaps
ao = nodes.new(type='ShaderNodeAmbientOcclusion')
ao.location = (-250, 450)
ao.samples = 16
ao.inputs['Distance'].default_value = 0.35

ao_ramp = nodes.new(type='ShaderNodeValToRGB')
ao_ramp.location = (0, 450)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.05, 0.03, 0.02, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.82
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs['AO'], ao_ramp.inputs['Fac'])

ao_mult = nodes.new(type='ShaderNodeMix')
ao_mult.location = (280, 220)
ao_mult.data_type = 'RGBA'
ao_mult.blend_type = 'MULTIPLY'
ao_mult.inputs['Factor'].default_value = 0.92
links.new(color_mix.outputs[2], ao_mult.inputs[6])
links.new(ao_ramp.outputs['Color'], ao_mult.inputs[7])
links.new(ao_mult.outputs[2], bsdf.inputs['Base Color'])

# Vertically stretched Noise for prominent wet raindrop streaks
streak_map = nodes.new(type='ShaderNodeMapping')
streak_map.location = (-850, -550)
streak_map.inputs['Scale'].default_value = (14.0, 14.0, 1.0)
links.new(tex_coord.outputs['Object'], streak_map.inputs['Vector'])

streak_noise = nodes.new(type='ShaderNodeTexNoise')
streak_noise.location = (-600, -550)
streak_noise.inputs['Scale'].default_value = 3.2
streak_noise.inputs['Detail'].default_value = 6.0
streak_noise.inputs['Roughness'].default_value = 0.5
links.new(streak_map.outputs['Vector'], streak_noise.inputs['Vector'])

streak_ramp = nodes.new(type='ShaderNodeValToRGB')
streak_ramp.location = (-350, -550)
streak_ramp.color_ramp.elements[0].position = 0.38
streak_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
streak_ramp.color_ramp.elements[1].position = 0.56
streak_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(streak_noise.outputs['Fac'], streak_ramp.inputs['Fac'])

# Drive Roughness (damp clay ~0.52, wet streaks ~0.03)
rough_map = nodes.new(type='ShaderNodeMapRange')
rough_map.location = (120, -450)
rough_map.inputs['From Min'].default_value = 0.0
rough_map.inputs['From Max'].default_value = 1.0
rough_map.inputs['To Min'].default_value = 0.52
rough_map.inputs['To Max'].default_value = 0.03
links.new(streak_ramp.outputs['Color'], rough_map.inputs['Value'])
links.new(rough_map.outputs['Result'], bsdf.inputs['Roughness'])

# Drive Coat Weight for prominent wet sheen (0.20 damp base, 1.0 wet streaks)
coat_map = nodes.new(type='ShaderNodeMapRange')
coat_map.location = (120, -250)
coat_map.inputs['From Min'].default_value = 0.0
coat_map.inputs['From Max'].default_value = 1.0
coat_map.inputs['To Min'].default_value = 0.20
coat_map.inputs['To Max'].default_value = 1.0
links.new(streak_ramp.outputs['Color'], coat_map.inputs['Value'])
links.new(coat_map.outputs['Result'], bsdf.inputs['Coat Weight'])

# Weathered clay Bump: Brick overlaps + barrel wave profile + fine clay noise
fine_noise = nodes.new(type='ShaderNodeTexNoise')
fine_noise.location = (-500, -800)
fine_noise.inputs['Scale'].default_value = 35.0
fine_noise.inputs['Detail'].default_value = 10.0
fine_noise.inputs['Roughness'].default_value = 0.7
links.new(mapping.outputs['Vector'], fine_noise.inputs['Vector'])

barrel_scale = nodes.new(type='ShaderNodeMath')
barrel_scale.location = (-250, -700)
barrel_scale.operation = 'MULTIPLY'
barrel_scale.inputs[1].default_value = 0.45
links.new(barrel_wave.outputs['Fac'], barrel_scale.inputs[0])

fine_scale = nodes.new(type='ShaderNodeMath')
fine_scale.location = (-250, -820)
fine_scale.operation = 'MULTIPLY'
fine_scale.inputs[1].default_value = 0.22
links.new(fine_noise.outputs['Fac'], fine_scale.inputs[0])

bump_add1 = nodes.new(type='ShaderNodeMath')
bump_add1.location = (-50, -680)
bump_add1.operation = 'ADD'
links.new(brick.outputs['Fac'], bump_add1.inputs[0])
links.new(barrel_scale.outputs['Value'], bump_add1.inputs[1])

bump_add2 = nodes.new(type='ShaderNodeMath')
bump_add2.location = (120, -720)
bump_add2.operation = 'ADD'
links.new(bump_add1.outputs['Value'], bump_add2.inputs[0])
links.new(fine_scale.outputs['Value'], bump_add2.inputs[1])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (340, -650)
bump.inputs['Strength'].default_value = 0.75
bump.inputs['Distance'].default_value = 0.05
links.new(bump_add2.outputs['Value'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
