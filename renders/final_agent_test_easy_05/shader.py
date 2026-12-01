import bpy

mat = bpy.data.materials.new(name="RadiantMagentaPlasma")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

# Pure Emission shader (no glossy/stone-like specular highlights)
emission = nodes.new("ShaderNodeEmission")
emission.location = (650, 0)
links.new(emission.outputs["Emission"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.8, 1.8, 1.8)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Domain warp noise for swirling plasma
warp_noise = nodes.new("ShaderNodeTexNoise")
warp_noise.location = (-500, -180)
warp_noise.inputs["Scale"].default_value = 2.2
warp_noise.inputs["Detail"].default_value = 6.0
warp_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

# Mix original vector with warped noise
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-300, 0)
mix_vec.inputs["Factor"].default_value = 0.45
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(warp_noise.outputs["Color"], mix_vec.inputs["B"])

# Primary plasma wave (swirling energy veins)
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-80, 140)
wave.wave_type = "RINGS"
wave.rings_direction = "SPHERICAL"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 3.0
wave.inputs["Distortion"].default_value = 9.0
wave.inputs["Detail"].default_value = 6.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Secondary fine plasma noise
fine_noise = nodes.new("ShaderNodeTexNoise")
fine_noise.location = (-80, -140)
fine_noise.inputs["Scale"].default_value = 6.0
fine_noise.inputs["Detail"].default_value = 8.0
fine_noise.inputs["Roughness"].default_value = 0.6
fine_noise.inputs["Distortion"].default_value = 2.0
links.new(mix_vec.outputs["Result"], fine_noise.inputs["Vector"])

# Combine wave and fine noise (screen-like / boosted blend)
combine = nodes.new("ShaderNodeMath")
combine.operation = "MULTIPLY"
combine.location = (120, 40)
links.new(wave.outputs["Fac"], combine.inputs[0])
links.new(fine_noise.outputs["Fac"], combine.inputs[1])

# ColorRamp for vibrant radiant magenta hues
ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (320, 160)
elems = ramp.color_ramp.elements
elems[0].position = 0.05
elems[0].color = (0.28, 0.0, 0.38, 1.0)  # Deep vibrant violet-magenta

mid = elems.new(0.32)
mid.color = (1.0, 0.03, 0.72, 1.0)  # Vibrant neon magenta

elems[1].position = 0.72
elems[1].color = (1.0, 0.75, 0.98, 1.0)  # Hot white-magenta core

links.new(combine.outputs["Value"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], emission.inputs["Color"])

# Strong emission strength
strength_pow = nodes.new("ShaderNodeMath")
strength_pow.operation = "POWER"
strength_pow.location = (160, -160)
strength_pow.inputs[1].default_value = 1.2
links.new(combine.outputs["Value"], strength_pow.inputs[0])

strength_mult = nodes.new("ShaderNodeMath")
strength_mult.operation = "MULTIPLY_ADD"
strength_mult.location = (380, -160)
strength_mult.inputs[1].default_value = 45.0
strength_mult.inputs[2].default_value = 4.5
links.new(strength_pow.outputs["Value"], strength_mult.inputs[0])
links.new(strength_mult.outputs["Value"], emission.inputs["Strength"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
