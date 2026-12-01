import bpy

# Create or get material
mat_name = "Heirloom_Walnut_Brass_Marquetry"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output and Principled BSDF
output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (900, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (600, 0)
bsdf.inputs['Coat Roughness'].default_value = 0.03
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

# Texture Coordinates
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-1000, 0)

# Wood Grain Mapping
wood_mapping = nodes.new(type='ShaderNodeMapping')
wood_mapping.location = (-800, 200)
wood_mapping.inputs['Scale'].default_value = (1.0, 4.5, 1.0)
links.new(tex_coord.outputs['Object'], wood_mapping.inputs['Vector'])

# Noise for wood grain distortion
noise = nodes.new(type='ShaderNodeTexNoise')
noise.location = (-600, 350)
noise.inputs['Scale'].default_value = 3.5
noise.inputs['Detail'].default_value = 8.0
noise.inputs['Roughness'].default_value = 0.65
links.new(wood_mapping.outputs['Vector'], noise.inputs['Vector'])

# Mix Mapping Vector with Noise for organic distortion
vector_mix = nodes.new(type='ShaderNodeMix')
vector_mix.data_type = 'RGBA'
vector_mix.location = (-400, 250)
vector_mix.inputs[0].default_value = 0.15
links.new(wood_mapping.outputs['Vector'], vector_mix.inputs[6])
links.new(noise.outputs['Color'], vector_mix.inputs[7])

# Wave Texture for walnut grain
wave = nodes.new(type='ShaderNodeTexWave')
wave.location = (-200, 250)
wave.wave_type = 'BANDS'
wave.bands_direction = 'X'
wave.wave_profile = 'SIN'
wave.inputs['Scale'].default_value = 4.0
wave.inputs['Distortion'].default_value = 6.5
wave.inputs['Detail'].default_value = 6.0
links.new(vector_mix.outputs[2], wave.inputs['Vector'])

# Walnut Color Ramp
walnut_ramp = nodes.new(type='ShaderNodeValToRGB')
walnut_ramp.location = (0, 250)
elems = walnut_ramp.color_ramp.elements
elems[0].position = 0.0
elems[0].color = (0.032, 0.014, 0.007, 1.0)
elems[1].position = 0.85
elems[1].color = (0.20, 0.085, 0.032, 1.0)
mid_elem = walnut_ramp.color_ramp.elements.new(0.45)
mid_elem.color = (0.095, 0.038, 0.015, 1.0)
links.new(wave.outputs['Fac'], walnut_ramp.inputs['Fac'])

# Brass Marquetry Brick Pattern
brick = nodes.new(type='ShaderNodeTexBrick')
brick.location = (-400, -150)
brick.offset = 0.5
brick.squash = 1.0
brick.inputs['Scale'].default_value = 3.5
brick.inputs['Mortar Size'].default_value = 0.022
brick.inputs['Mortar Smooth'].default_value = 0.0
brick.inputs['Bias'].default_value = 0.0
brick.inputs['Brick Width'].default_value = 0.5
brick.inputs['Row Height'].default_value = 0.25
brick.inputs['Color1'].default_value = (0.0, 0.0, 0.0, 1.0)
brick.inputs['Color2'].default_value = (0.0, 0.0, 0.0, 1.0)
brick.inputs['Mortar'].default_value = (1.0, 1.0, 1.0, 1.0)
links.new(tex_coord.outputs['Object'], brick.inputs['Vector'])

# Mix Walnut Color and Brass Color
color_mix = nodes.new(type='ShaderNodeMix')
color_mix.data_type = 'RGBA'
color_mix.location = (300, 150)
color_mix.inputs[7].default_value = (0.85, 0.62, 0.22, 1.0)
links.new(brick.outputs['Fac'], color_mix.inputs[0])
links.new(walnut_ramp.outputs['Color'], color_mix.inputs[6])
links.new(color_mix.outputs[2], bsdf.inputs['Base Color'])

# Metallic (0 for wood, 1 for brass)
links.new(brick.outputs['Fac'], bsdf.inputs['Metallic'])

# Roughness (0.22 for wood, 0.14 for brass)
rough_mix = nodes.new(type='ShaderNodeMix')
rough_mix.data_type = 'FLOAT'
rough_mix.location = (300, -20)
rough_mix.inputs[2].default_value = 0.22
rough_mix.inputs[3].default_value = 0.14
links.new(brick.outputs['Fac'], rough_mix.inputs[0])
links.new(rough_mix.outputs[0], bsdf.inputs['Roughness'])

# Coat Weight (1.0 lacquer over wood, 0.2 over brass)
coat_mix = nodes.new(type='ShaderNodeMix')
coat_mix.data_type = 'FLOAT'
coat_mix.location = (300, -160)
coat_mix.inputs[2].default_value = 1.0
coat_mix.inputs[3].default_value = 0.2
links.new(brick.outputs['Fac'], coat_mix.inputs[0])
links.new(coat_mix.outputs[0], bsdf.inputs['Coat Weight'])

# Subtle grain vs. seam Bump
grain_mult = nodes.new(type='ShaderNodeMath')
grain_mult.operation = 'MULTIPLY'
grain_mult.location = (0, -320)
grain_mult.inputs[1].default_value = 0.25
links.new(wave.outputs['Fac'], grain_mult.inputs[0])

seam_mult = nodes.new(type='ShaderNodeMath')
seam_mult.operation = 'MULTIPLY'
seam_mult.location = (0, -460)
seam_mult.inputs[1].default_value = 0.6
links.new(brick.outputs['Fac'], seam_mult.inputs[0])

bump_sub = nodes.new(type='ShaderNodeMath')
bump_sub.operation = 'SUBTRACT'
bump_sub.location = (200, -380)
links.new(grain_mult.outputs['Value'], bump_sub.inputs[0])
links.new(seam_mult.outputs['Value'], bump_sub.inputs[1])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (400, -350)
bump.inputs['Strength'].default_value = 0.08
bump.inputs['Distance'].default_value = 0.01
links.new(bump_sub.outputs['Value'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
