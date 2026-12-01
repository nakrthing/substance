import bpy

# Create or get material
mat_name = "Charred_Campfire_Embers"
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
output.location = (950, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (650, 0)
bsdf.inputs['IOR'].default_value = 1.5
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# 1. Coordinates & Organic Distortion
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1000, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-800, 0)
# Stretch along Z for vertical wood bark grain
mapping.inputs['Scale'].default_value = (2.2, 2.2, 0.5)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

distort_noise = nodes.new(type='ShaderNodeTexNoise')
distort_noise.location = (-600, -180)
distort_noise.inputs['Scale'].default_value = 4.0
distort_noise.inputs['Detail'].default_value = 6.0
distort_noise.inputs['Roughness'].default_value = 0.65
links.new(mapping.outputs['Vector'], distort_noise.inputs['Vector'])

mix_vec = nodes.new(type='ShaderNodeMix')
mix_vec.data_type = 'VECTOR'
mix_vec.location = (-400, 0)
mix_vec.inputs['Factor'].default_value = 0.16
links.new(mapping.outputs['Vector'], mix_vec.inputs['A'])
links.new(distort_noise.outputs['Color'], mix_vec.inputs['B'])

# 2. Voronoi (Distance to Edge) for Deep Cracks & Elongated Bark Noise
voronoi = nodes.new(type='ShaderNodeTexVoronoi')
voronoi.location = (-180, 160)
voronoi.feature = 'DISTANCE_TO_EDGE'
voronoi.inputs['Scale'].default_value = 5.5
voronoi.inputs['Randomness'].default_value = 0.9
links.new(mix_vec.outputs['Result'], voronoi.inputs['Vector'])

# Bark grain mapping (tighter XY for fibrous wood grain)
bark_mapping = nodes.new(type='ShaderNodeMapping')
bark_mapping.location = (-400, -240)
bark_mapping.inputs['Scale'].default_value = (3.5, 3.5, 0.7)
links.new(mix_vec.outputs['Result'], bark_mapping.inputs['Vector'])

bark_noise = nodes.new(type='ShaderNodeTexNoise')
bark_noise.location = (-180, -240)
bark_noise.inputs['Scale'].default_value = 10.0
bark_noise.inputs['Detail'].default_value = 12.0
bark_noise.inputs['Roughness'].default_value = 0.78
links.new(bark_mapping.outputs['Vector'], bark_noise.inputs['Vector'])

# 3. Crevice Mask for Glowing Embers (thin, non-uniform crevices)
crack_ramp = nodes.new(type='ShaderNodeValToRGB')
crack_ramp.location = (80, 260)
crack_ramp.color_ramp.elements[0].position = 0.0
crack_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
crack_ramp.color_ramp.elements[1].position = 0.024
crack_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs['Distance'], crack_ramp.inputs['Fac'])

# Modulate ember intensity with low-frequency noise so some cracks are cooled/dark
heat_noise = nodes.new(type='ShaderNodeTexNoise')
heat_noise.location = (-180, 420)
heat_noise.inputs['Scale'].default_value = 2.0
heat_noise.inputs['Detail'].default_value = 4.0
heat_noise.inputs['Roughness'].default_value = 0.6
links.new(mapping.outputs['Vector'], heat_noise.inputs['Vector'])

heat_ramp = nodes.new(type='ShaderNodeValToRGB')
heat_ramp.location = (80, 460)
heat_ramp.color_ramp.elements[0].position = 0.38
heat_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
heat_ramp.color_ramp.elements[1].position = 0.68
heat_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(heat_noise.outputs['Fac'], heat_ramp.inputs['Fac'])

ember_mask = nodes.new(type='ShaderNodeMath')
ember_mask.operation = 'MULTIPLY'
ember_mask.location = (340, 320)
links.new(crack_ramp.outputs['Color'], ember_mask.inputs[0])
links.new(heat_ramp.outputs['Color'], ember_mask.inputs[1])

# Emission Color (deep saturated red to glowing orange-red, avoiding peach-white blowout)
ember_color_ramp = nodes.new(type='ShaderNodeValToRGB')
ember_color_ramp.location = (340, 100)
ember_color_ramp.color_ramp.elements[0].position = 0.0
ember_color_ramp.color_ramp.elements[0].color = (0.35, 0.005, 0.0, 1.0)
e_mid = ember_color_ramp.color_ramp.elements.new(0.5)
e_mid.color = (1.0, 0.07, 0.001, 1.0)
ember_color_ramp.color_ramp.elements[2].position = 1.0
ember_color_ramp.color_ramp.elements[2].color = (1.0, 0.22, 0.005, 1.0)
links.new(ember_mask.outputs['Value'], ember_color_ramp.inputs['Fac'])

# Emission Strength (controlled to preserve rich orange-red saturation)
emission_strength = nodes.new(type='ShaderNodeMath')
emission_strength.operation = 'MULTIPLY'
emission_strength.location = (480, 260)
emission_strength.inputs[1].default_value = 5.5
links.new(ember_mask.outputs['Value'], emission_strength.inputs[0])

links.new(ember_color_ramp.outputs['Color'], bsdf.inputs['Emission Color'])
links.new(emission_strength.outputs['Value'], bsdf.inputs['Emission Strength'])

# 4. Base Color (Matte Blackened Charcoal with subtle ashy grain variation)
base_ramp = nodes.new(type='ShaderNodeValToRGB')
base_ramp.location = (180, -40)
base_ramp.color_ramp.elements[0].position = 0.25
base_ramp.color_ramp.elements[0].color = (0.006, 0.006, 0.006, 1.0)
base_ramp.color_ramp.elements[1].position = 0.78
base_ramp.color_ramp.elements[1].color = (0.032, 0.028, 0.026, 1.0)
links.new(bark_noise.outputs['Fac'], base_ramp.inputs['Fac'])
links.new(base_ramp.outputs['Color'], bsdf.inputs['Base Color'])

# 5. Roughness (High matte 0.82 - 0.96)
rough_ramp = nodes.new(type='ShaderNodeValToRGB')
rough_ramp.location = (180, -240)
rough_ramp.color_ramp.elements[0].position = 0.2
rough_ramp.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1.0)
rough_ramp.color_ramp.elements[1].position = 0.8
rough_ramp.color_ramp.elements[1].color = (0.96, 0.96, 0.96, 1.0)
links.new(bark_noise.outputs['Fac'], rough_ramp.inputs['Fac'])
links.new(rough_ramp.outputs['Color'], bsdf.inputs['Roughness'])

# 6. Bump (Deep Voronoi cracks + strong fibrous Bark Noise)
bump_crack_ramp = nodes.new(type='ShaderNodeValToRGB')
bump_crack_ramp.location = (100, -440)
bump_crack_ramp.color_ramp.elements[0].position = 0.0
bump_crack_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
bump_crack_ramp.color_ramp.elements[1].position = 0.14
bump_crack_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs['Distance'], bump_crack_ramp.inputs['Fac'])

bump_mix = nodes.new(type='ShaderNodeMath')
bump_mix.operation = 'MULTIPLY_ADD'
bump_mix.location = (340, -420)
bump_mix.inputs[1].default_value = 0.65
links.new(bump_crack_ramp.outputs['Color'], bump_mix.inputs[0])

bark_bump_scale = nodes.new(type='ShaderNodeMath')
bark_bump_scale.operation = 'MULTIPLY'
bark_bump_scale.location = (180, -600)
bark_bump_scale.inputs[1].default_value = 0.45
links.new(bark_noise.outputs['Fac'], bark_bump_scale.inputs[0])
links.new(bark_bump_scale.outputs['Value'], bump_mix.inputs[2])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (480, -360)
bump.inputs['Strength'].default_value = 0.95
bump.inputs['Distance'].default_value = 0.05
links.new(bump_mix.outputs['Value'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects['ShaderBall']
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
