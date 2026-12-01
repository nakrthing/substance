import bpy

mat = bpy.data.materials.new(name="WeatheredCinderBlock")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (950, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (650, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-950, 0)

# Brick Texture
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-650, 200)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs["Scale"].default_value = 6.0
brick.inputs["Mortar Size"].default_value = 0.025
brick.inputs["Mortar Smooth"].default_value = 0.1
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.25
brick.inputs["Color1"].default_value = (0.33, 0.34, 0.35, 1.0)
brick.inputs["Color2"].default_value = (0.21, 0.22, 0.23, 1.0)
brick.inputs["Mortar"].default_value = (0.04, 0.04, 0.045, 1.0)
links.new(tex_coord.outputs["UV"], brick.inputs["Vector"])

# Fine Noise for porous cinder-block grain
noise_fine = nodes.new("ShaderNodeTexNoise")
noise_fine.location = (-650, -150)
noise_fine.inputs["Scale"].default_value = 45.0
noise_fine.inputs["Detail"].default_value = 12.0
noise_fine.inputs["Roughness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])

# Medium Noise for pitted concrete & surface breakup
noise_med = nodes.new("ShaderNodeTexNoise")
noise_med.location = (-650, -380)
noise_med.inputs["Scale"].default_value = 14.0
noise_med.inputs["Detail"].default_value = 8.0
noise_med.inputs["Roughness"].default_value = 0.75
links.new(tex_coord.outputs["Object"], noise_med.inputs["Vector"])

# Coarse Noise for larger weathered patches
noise_coarse = nodes.new("ShaderNodeTexNoise")
noise_coarse.location = (-650, -610)
noise_coarse.inputs["Scale"].default_value = 3.5
noise_coarse.inputs["Detail"].default_value = 5.0
noise_coarse.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_coarse.inputs["Vector"])

# Contrast Ramp for Coarse Weathering
ramp_weather = nodes.new("ShaderNodeValToRGB")
ramp_weather.location = (-400, -550)
ramp_weather.color_ramp.elements[0].position = 0.28
ramp_weather.color_ramp.elements[0].color = (0.28, 0.28, 0.27, 1.0)
ramp_weather.color_ramp.elements[1].position = 0.72
ramp_weather.color_ramp.elements[1].color = (1.0, 1.0, 0.98, 1.0)
links.new(noise_coarse.outputs["Fac"], ramp_weather.inputs["Fac"])

# Mix Brick Color with Coarse Weathering (Multiply)
mix_weather = nodes.new("ShaderNodeMix")
mix_weather.data_type = "RGBA"
mix_weather.blend_type = "MULTIPLY"
mix_weather.location = (-150, 220)
mix_weather.inputs[0].default_value = 0.65  # Factor
links.new(brick.outputs["Color"], mix_weather.inputs[6])  # A
links.new(ramp_weather.outputs["Color"], mix_weather.inputs[7])  # B

# Mix in Medium/Fine Noise for gritty surface color variation (Overlay)
mix_grit = nodes.new("ShaderNodeMix")
mix_grit.data_type = "RGBA"
mix_grit.blend_type = "OVERLAY"
mix_grit.location = (100, 220)
mix_grit.inputs[0].default_value = 0.35  # Factor
links.new(mix_weather.outputs[2], mix_grit.inputs[6])  # A
links.new(noise_med.outputs["Color"], mix_grit.inputs[7])  # B

# Roughness variation
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (250, -40)
map_rough.inputs["From Min"].default_value = 0.25
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.75
map_rough.inputs["To Max"].default_value = 0.98
links.new(noise_fine.outputs["Fac"], map_rough.inputs["Value"])

# Height for Bump: invert Brick Fac (mortar=0, brick=1) and add strong fine + medium noise
math_inv = nodes.new("ShaderNodeMath")
math_inv.operation = "SUBTRACT"
math_inv.location = (-300, -120)
math_inv.inputs[0].default_value = 1.0
links.new(brick.outputs["Fac"], math_inv.inputs[1])

math_fine_amp = nodes.new("ShaderNodeMath")
math_fine_amp.operation = "MULTIPLY"
math_fine_amp.location = (-300, -270)
math_fine_amp.inputs[1].default_value = 0.55
links.new(noise_fine.outputs["Fac"], math_fine_amp.inputs[0])

math_med_amp = nodes.new("ShaderNodeMath")
math_med_amp.operation = "MULTIPLY"
math_med_amp.location = (-300, -410)
math_med_amp.inputs[1].default_value = 0.45
links.new(noise_med.outputs["Fac"], math_med_amp.inputs[0])

math_noise_sum = nodes.new("ShaderNodeMath")
math_noise_sum.operation = "ADD"
math_noise_sum.location = (-100, -330)
links.new(math_fine_amp.outputs["Value"], math_noise_sum.inputs[0])
links.new(math_med_amp.outputs["Value"], math_noise_sum.inputs[1])

math_height = nodes.new("ShaderNodeMath")
math_height.operation = "ADD"
math_height.location = (100, -240)
links.new(math_inv.outputs["Value"], math_height.inputs[0])
links.new(math_noise_sum.outputs["Value"], math_height.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (350, -240)
bump.inputs["Strength"].default_value = 0.90
bump.inputs["Distance"].default_value = 0.045
links.new(math_height.outputs["Value"], bump.inputs["Height"])

# Connect to BSDF
links.new(mix_grit.outputs[2], bsdf.inputs["Base Color"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
