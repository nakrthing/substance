import bpy

mat = bpy.data.materials.new(name="RadiantMagentaPlasma")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Base Color"].default_value = (0.015, 0.002, 0.02, 1.0)
bsdf.inputs["Roughness"].default_value = 0.15
bsdf.inputs["IOR"].default_value = 1.45
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# Primary Noise for plasma swirl
noise1 = nodes.new("ShaderNodeTexNoise")
noise1.location = (-650, 200)
noise1.inputs["Scale"].default_value = 3.2
noise1.inputs["Detail"].default_value = 8.0
noise1.inputs["Roughness"].default_value = 0.6
noise1.inputs["Distortion"].default_value = 1.5
links.new(tex_coord.outputs["Object"], noise1.inputs["Vector"])

# Vector Mix to distort coordinates for filaments
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-400, 100)
mix_vec.inputs["Factor"].default_value = 0.45
links.new(tex_coord.outputs["Object"], mix_vec.inputs["A"])
links.new(noise1.outputs["Color"], mix_vec.inputs["B"])

# Wave Texture for swirling plasma filaments
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-180, 150)
wave.wave_type = "BANDS"
wave.bands_direction = "DIAGONAL"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 2.5
wave.inputs["Distortion"].default_value = 6.0
wave.inputs["Detail"].default_value = 6.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Secondary fine noise for plasma energy variation
noise2 = nodes.new("ShaderNodeTexNoise")
noise2.location = (-180, -150)
noise2.inputs["Scale"].default_value = 8.0
noise2.inputs["Detail"].default_value = 10.0
noise2.inputs["Roughness"].default_value = 0.65
links.new(mix_vec.outputs["Result"], noise2.inputs["Vector"])

# Combine Wave and Noise2
mix_mask = nodes.new("ShaderNodeMix")
mix_mask.data_type = "FLOAT"
mix_mask.location = (50, 100)
mix_mask.inputs["Factor"].default_value = 0.35
links.new(wave.outputs["Fac"], mix_mask.inputs["A"])
links.new(noise2.outputs["Fac"], mix_mask.inputs["B"])

# ColorRamp for Radiant Magenta Plasma Emission Color
ramp_color = nodes.new("ShaderNodeValToRGB")
ramp_color.location = (260, 220)
cr = ramp_color.color_ramp
cr.elements[0].position = 0.15
cr.elements[0].color = (0.04, 0.0, 0.08, 1.0)  # Deep violet
cr.elements[1].position = 0.85
cr.elements[1].color = (1.0, 0.75, 0.98, 1.0)  # White-hot magenta core

e1 = cr.elements.new(0.45)
e1.color = (0.55, 0.0, 0.45, 1.0)  # Rich dark magenta
e2 = cr.elements.new(0.68)
e2.color = (1.0, 0.05, 0.75, 1.0)  # Radiant neon magenta

links.new(mix_mask.outputs["Result"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], bsdf.inputs["Emission Color"])

# Layer Weight for Fresnel edge glow depth
layer_weight = nodes.new("ShaderNodeLayerWeight")
layer_weight.location = (50, -180)
layer_weight.inputs["Blend"].default_value = 0.35

# Map plasma mask to high emission strength (4.0 to 22.0)
map_range = nodes.new("ShaderNodeMapRange")
map_range.location = (260, -20)
map_range.inputs["From Min"].default_value = 0.2
map_range.inputs["From Max"].default_value = 0.9
map_range.inputs["To Min"].default_value = 3.5
map_range.inputs["To Max"].default_value = 22.0
links.new(mix_mask.outputs["Result"], map_range.inputs["Value"])

# Boost emission slightly at grazing angles
math_add = nodes.new("ShaderNodeMath")
math_add.operation = "MULTIPLY_ADD"
math_add.location = (430, -80)
math_add.inputs[1].default_value = 8.0
links.new(layer_weight.outputs["Facing"], math_add.inputs[0])
links.new(map_range.outputs["Result"], math_add.inputs[2])
links.new(math_add.outputs["Value"], bsdf.inputs["Emission Strength"])

# Subtle Bump for surface energy ripples
bump = nodes.new("ShaderNodeBump")
bump.location = (380, -280)
bump.inputs["Strength"].default_value = 0.08
bump.inputs["Distance"].default_value = 0.02
links.new(mix_mask.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
