import bpy

# Create or get the material
mat_name = "RadiantMagentaPlasma"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output node
output_node = nodes.new(type='ShaderNodeOutputMaterial')
output_node.location = (800, 0)

# Emission shader
emission = nodes.new(type='ShaderNodeEmission')
emission.location = (550, 0)

# Texture Coordinate
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-800, 0)

# Primary Noise Texture for plasma swirls
noise_1 = nodes.new(type='ShaderNodeTexNoise')
noise_1.location = (-500, 150)
noise_1.inputs['Scale'].default_value = 3.5
noise_1.inputs['Detail'].default_value = 8.0
noise_1.inputs['Roughness'].default_value = 0.6
noise_1.inputs['Distortion'].default_value = 2.5

# Secondary Noise Texture for fine plasma filaments
noise_2 = nodes.new(type='ShaderNodeTexNoise')
noise_2.location = (-500, -150)
noise_2.inputs['Scale'].default_value = 10.0
noise_2.inputs['Detail'].default_value = 12.0
noise_2.inputs['Roughness'].default_value = 0.7
noise_2.inputs['Distortion'].default_value = 1.2

# Multiply/Mix the two noise patterns
math_mix = nodes.new(type='ShaderNodeMath')
math_mix.location = (-250, 50)
math_mix.operation = 'MULTIPLY'

# ColorRamp for plasma color gradient (deep violet -> vibrant magenta -> hot white-pink core)
color_ramp = nodes.new(type='ShaderNodeValToRGB')
color_ramp.location = (0, 150)
elements = color_ramp.color_ramp.elements
elements[0].position = 0.05
elements[0].color = (0.08, 0.0, 0.15, 1.0)  # Deep purple-violet
elements[1].position = 0.45
elements[1].color = (1.0, 0.02, 0.55, 1.0)  # Radiant magenta

core_elem = color_ramp.color_ramp.elements.new(0.75)
core_elem.color = (1.0, 0.6, 0.9, 1.0)  # Bright hot pink-white core

# Layer Weight for fresnel/edge plasma intensity boost
layer_weight = nodes.new(type='ShaderNodeLayerWeight')
layer_weight.location = (-250, -200)
layer_weight.inputs['Blend'].default_value = 0.35

# Combine noise factor and layer weight for strong glow intensity
strength_ramp = nodes.new(type='ShaderNodeValToRGB')
strength_ramp.location = (0, -150)
strength_ramp.color_ramp.elements[0].position = 0.1
strength_ramp.color_ramp.elements[0].color = (0.15, 0.15, 0.15, 1.0)
strength_ramp.color_ramp.elements[1].position = 0.8
strength_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

add_fresnel = nodes.new(type='ShaderNodeMath')
add_fresnel.location = (250, -150)
add_fresnel.operation = 'ADD'

mult_strength = nodes.new(type='ShaderNodeMath')
mult_strength.location = (400, -150)
mult_strength.operation = 'MULTIPLY'
mult_strength.inputs[1].default_value = 25.0  # Strong glow intensity

# Link nodes
links.new(tex_coord.outputs['Object'], noise_1.inputs['Vector'])
links.new(tex_coord.outputs['Object'], noise_2.inputs['Vector'])

links.new(noise_1.outputs['Fac'], math_mix.inputs[0])
links.new(noise_2.outputs['Fac'], math_mix.inputs[1])

links.new(math_mix.outputs['Value'], color_ramp.inputs['Fac'])
links.new(math_mix.outputs['Value'], strength_ramp.inputs['Fac'])

links.new(strength_ramp.outputs['Color'], add_fresnel.inputs[0])
links.new(layer_weight.outputs['Facing'], add_fresnel.inputs[1])

links.new(add_fresnel.outputs['Value'], mult_strength.inputs[0])

links.new(color_ramp.outputs['Color'], emission.inputs['Color'])
links.new(mult_strength.outputs['Value'], emission.inputs['Strength'])
links.new(emission.outputs['Emission'], output_node.inputs['Surface'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
