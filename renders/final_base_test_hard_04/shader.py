import bpy

mat = bpy.data.materials.new(name="Nero_Marquina_Marble")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (800, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (500, 0)
bsdf.inputs['IOR'].default_value = 1.5
bsdf.inputs['Roughness'].default_value = 0.045
bsdf.inputs['Coat Weight'].default_value = 0.35
bsdf.inputs['Coat Roughness'].default_value = 0.02
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Coordinates
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-800, 0)

mapping = nodes.new(type='ShaderNodeMapping')
mapping.location = (-600, 0)
links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

# Noise for distortion
noise = nodes.new(type='ShaderNodeTexNoise')
noise.location = (-400, -200)
noise.inputs['Scale'].default_value = 3.2
noise.inputs['Detail'].default_value = 8.0
noise.inputs['Roughness'].default_value = 0.65
links.new(mapping.outputs['Vector'], noise.inputs['Vector'])

# Distort coordinates
vec_scale = nodes.new(type='ShaderNodeVectorMath')
vec_scale.location = (-200, -200)
vec_scale.operation = 'SCALE'
vec_scale.inputs['Scale'].default_value = 0.45
links.new(noise.outputs['Color'], vec_scale.inputs[0])

vec_add = nodes.new(type='ShaderNodeVectorMath')
vec_add.location = (-40, 0)
vec_add.operation = 'ADD'
links.new(mapping.outputs['Vector'], vec_add.inputs[0])
links.new(vec_scale.outputs['Vector'], vec_add.inputs[1])

# Wave Texture for veins
wave = nodes.new(type='ShaderNodeTexWave')
wave.location = (140, 0)
wave.wave_type = 'BANDS'
wave.bands_direction = 'DIAGONAL'
wave.wave_profile = 'SAW'
wave.inputs['Scale'].default_value = 1.8
wave.inputs['Distortion'].default_value = 8.5
wave.inputs['Detail'].default_value = 6.0
wave.inputs['Detail Scale'].default_value = 2.0
links.new(vec_add.outputs['Vector'], wave.inputs['Vector'])

# Color Ramp for crisp golden-white lightning veins on black marble
ramp = nodes.new(type='ShaderNodeValToRGB')
ramp.location = (300, 100)
elements = ramp.color_ramp.elements
elements[0].position = 0.0
elements[0].color = (0.01, 0.01, 0.012, 1.0)
elements[1].position = 0.89
elements[1].color = (0.015, 0.015, 0.018, 1.0)

e_gold = elements.new(0.94)
e_gold.color = (0.78, 0.54, 0.18, 1.0)

e_white = elements.new(0.97)
e_white.color = (0.96, 0.93, 0.86, 1.0)

links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

# Assign to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
