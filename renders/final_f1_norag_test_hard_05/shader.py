import bpy

# Ensure we have a clean material
mat_name = "Charred_Campfire_Embers"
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
out_node = nodes.new(type='ShaderNodeOutputMaterial')
out_node.location = (800, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (450, 0)
bsdf.inputs['Metallic'].default_value = 0.0
links.new(bsdf.outputs['BSDF'], out_node.inputs['Surface'])

# 1. Coordinates & Mapping (slightly stretched along Z for organic bark grain)
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1000, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-800, 0)
mapping.inputs['Scale'].default_value = (2.8, 2.8, 1.6)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

# 2. Coordinate Distortion for organic, irregular bark cracks
distort_noise = nodes.new(type='ShaderNodeTexNoise')
distort_noise.location = (-600, 200)
distort_noise.inputs['Scale'].default_value = 3.2
distort_noise.inputs['Detail'].default_value = 7.0
distort_noise.inputs['Roughness'].default_value = 0.7
links.new(mapping.outputs['Vector'], distort_noise.inputs['Vector'])

mix_vec = nodes.new(type='ShaderNodeMix')
mix_vec.data_type = 'VECTOR'
mix_vec.location = (-400, 100)
mix_vec.inputs['Factor'].default_value = 0.28
links.new(mapping.outputs['Vector'], mix_vec.inputs['A'])
links.new(distort_noise.outputs['Color'], mix_vec.inputs['B'])

# 3. Voronoi Cracks (Distance to Edge)
voronoi = nodes.new(type='ShaderNodeTexVoronoi')
voronoi.location = (-200, 100)
voronoi.feature = 'DISTANCE_TO_EDGE'
voronoi.inputs['Scale'].default_value = 4.2
voronoi.inputs['Randomness'].default_value = 0.92
links.new(mix_vec.outputs['Result'], voronoi.inputs['Vector'])

# Isolate only the narrowest, deepest crevices for glowing embers
crack_ramp = nodes.new(type='ShaderNodeValToRGB')
crack_ramp.location = (0, 250)
crack_ramp.color_ramp.elements[0].position = 0.0
crack_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
crack_ramp.color_ramp.elements[1].position = 0.026
crack_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs['Distance'], crack_ramp.inputs['Fac'])

# Modulate ember intensity with noise so some regions are cold/black and others glow
ember_mod_noise = nodes.new(type='ShaderNodeTexNoise')
ember_mod_noise.location = (-200, 400)
ember_mod_noise.inputs['Scale'].default_value = 1.8
ember_mod_noise.inputs['Detail'].default_value = 4.0
links.new(mapping.outputs['Vector'], ember_mod_noise.inputs['Vector'])

ember_mod_ramp = nodes.new(type='ShaderNodeValToRGB')
ember_mod_ramp.location = (0, 450)
ember_mod_ramp.color_ramp.elements[0].position = 0.42
ember_mod_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ember_mod_ramp.color_ramp.elements[1].position = 0.72
ember_mod_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ember_mod_noise.outputs['Fac'], ember_mod_ramp.inputs['Fac'])

ember_mask_mul = nodes.new(type='ShaderNodeMath')
ember_mask_mul.operation = 'MULTIPLY'
ember_mask_mul.location = (220, 350)
links.new(crack_ramp.outputs['Color'], ember_mask_mul.inputs[0])
links.new(ember_mod_ramp.outputs['Color'], ember_mask_mul.inputs[1])

# Emission Color (rich deep red to incandescent orange-red)
emission_ramp = nodes.new(type='ShaderNodeValToRGB')
emission_ramp.location = (220, 150)
emission_ramp.color_ramp.elements[0].position = 0.0
emission_ramp.color_ramp.elements[0].color = (0.65, 0.015, 0.0, 1.0)
emission_ramp.color_ramp.elements[1].position = 0.85
emission_ramp.color_ramp.elements[1].color = (1.0, 0.18, 0.005, 1.0)
links.new(ember_mask_mul.outputs['Value'], emission_ramp.inputs['Fac'])
links.new(emission_ramp.outputs['Color'], bsdf.inputs['Emission Color'])

# Emission Strength
emission_strength = nodes.new(type='ShaderNodeMath')
emission_strength.operation = 'MULTIPLY'
emission_strength.location = (280, -20)
emission_strength.inputs[1].default_value = 16.0
links.new(ember_mask_mul.outputs['Value'], emission_strength.inputs[0])
links.new(emission_strength.outputs['Value'], bsdf.inputs['Emission Strength'])

# 4. Charred Bark Base Color & Matte Roughness
char_noise = nodes.new(type='ShaderNodeTexNoise')
char_noise.location = (-200, -250)
char_noise.inputs['Scale'].default_value = 22.0
char_noise.inputs['Detail'].default_value = 12.0
char_noise.inputs['Roughness'].default_value = 0.85
links.new(mapping.outputs['Vector'], char_noise.inputs['Vector'])

base_color_ramp = nodes.new(type='ShaderNodeValToRGB')
base_color_ramp.location = (50, -150)
base_color_ramp.color_ramp.elements[0].position = 0.25
base_color_ramp.color_ramp.elements[0].color = (0.010, 0.009, 0.008, 1.0)
base_color_ramp.color_ramp.elements[1].position = 0.8
base_color_ramp.color_ramp.elements[1].color = (0.028, 0.024, 0.022, 1.0)
links.new(char_noise.outputs['Fac'], base_color_ramp.inputs['Fac'])
links.new(base_color_ramp.outputs['Color'], bsdf.inputs['Base Color'])

rough_map = nodes.new(type='ShaderNodeMapRange')
rough_map.location = (50, -350)
rough_map.inputs['From Min'].default_value = 0.0
rough_map.inputs['From Max'].default_value = 1.0
rough_map.inputs['To Min'].default_value = 0.88
rough_map.inputs['To Max'].default_value = 0.98
links.new(char_noise.outputs['Fac'], rough_map.inputs['Value'])
links.new(rough_map.outputs['Result'], bsdf.inputs['Roughness'])

# 5. Bump (Deep Cracks + Heavy Charred Bark Roughness)
crack_bump_clamp = nodes.new(type='ShaderNodeMapRange')
crack_bump_clamp.location = (-20, -520)
crack_bump_clamp.inputs['From Min'].default_value = 0.0
crack_bump_clamp.inputs['From Max'].default_value = 0.08
crack_bump_clamp.inputs['To Min'].default_value = 0.0
crack_bump_clamp.inputs['To Max'].default_value = 1.0
links.new(voronoi.outputs['Distance'], crack_bump_clamp.inputs['Value'])

bark_bump_scale = nodes.new(type='ShaderNodeMath')
bark_bump_scale.operation = 'MULTIPLY'
bark_bump_scale.location = (-20, -700)
bark_bump_scale.inputs[1].default_value = 0.55
links.new(char_noise.outputs['Fac'], bark_bump_scale.inputs[0])

bump_combine = nodes.new(type='ShaderNodeMath')
bump_combine.operation = 'ADD'
bump_combine.location = (160, -580)
links.new(crack_bump_clamp.outputs['Result'], bump_combine.inputs[0])
links.new(bark_bump_scale.outputs['Value'], bump_combine.inputs[1])

bump_node = nodes.new(type='ShaderNodeBump')
bump_node.location = (300, -520)
bump_node.inputs['Strength'].default_value = 0.9
bump_node.inputs['Distance'].default_value = 0.035
links.new(bump_combine.outputs['Value'], bump_node.inputs['Height'])
links.new(bump_node.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
