import bpy

mat = bpy.data.materials.new(name="Charred_Wood_Embers")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
bsdf.inputs["Roughness"].default_value = 0.9
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates & Mapping (elongated for wood bark grain)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 0.4)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise to distort Voronoi cracks
noise_distort = nodes.new("ShaderNodeTexNoise")
noise_distort.location = (-500, 200)
noise_distort.inputs["Scale"].default_value = 6.0
noise_distort.inputs["Detail"].default_value = 8.0
noise_distort.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-300, 100)
mix_vec.inputs["Factor"].default_value = 0.12
links.new(mapping.outputs["Vector"], mix_vec.inputs[4])
links.new(noise_distort.outputs["Color"], mix_vec.inputs[5])

# Voronoi for deep bark cracks
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-100, 100)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 7.0
links.new(mix_vec.outputs[1], voronoi.inputs["Vector"])

# Fine noise for charcoal surface texture
noise_fine = nodes.new("ShaderNodeTexNoise")
noise_fine.location = (-100, -200)
noise_fine.inputs["Scale"].default_value = 35.0
noise_fine.inputs["Detail"].default_value = 10.0
noise_fine.inputs["Roughness"].default_value = 0.75
links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

# Base Color: Matte blackened charcoal
ramp_base = nodes.new("ShaderNodeValToRGB")
ramp_base.location = (150, 300)
ramp_base.color_ramp.elements[0].position = 0.2
ramp_base.color_ramp.elements[0].color = (0.01, 0.009, 0.008, 1.0)
ramp_base.color_ramp.elements[1].position = 0.8
ramp_base.color_ramp.elements[1].color = (0.035, 0.03, 0.028, 1.0)
links.new(noise_fine.outputs["Fac"], ramp_base.inputs["Fac"])
links.new(ramp_base.outputs["Color"], bsdf.inputs["Base Color"])

# Emission Color: Glowing orange-red incandescent cracks
ramp_emit = nodes.new("ShaderNodeValToRGB")
ramp_emit.location = (150, 50)
ramp_emit.color_ramp.elements[0].position = 0.0
ramp_emit.color_ramp.elements[0].color = (1.0, 0.45, 0.04, 1.0)
e1 = ramp_emit.color_ramp.elements.new(0.03)
e1.color = (0.95, 0.12, 0.01, 1.0)
ramp_emit.color_ramp.elements[2].position = 0.08
ramp_emit.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], ramp_emit.inputs["Fac"])
links.new(ramp_emit.outputs["Color"], bsdf.inputs["Emission Color"])

# Modulate emission strength with noise so embers vary in intensity
map_emit = nodes.new("ShaderNodeMapRange")
map_emit.location = (150, -150)
map_emit.inputs["From Min"].default_value = 0.3
map_emit.inputs["From Max"].default_value = 0.75
map_emit.inputs["To Min"].default_value = 2.0
map_emit.inputs["To Max"].default_value = 18.0
links.new(noise_distort.outputs["Fac"], map_emit.inputs["Value"])
links.new(map_emit.outputs["Result"], bsdf.inputs["Emission Strength"])

# Bump: Combine Voronoi cracks and fine charcoal noise
math_bump = nodes.new("ShaderNodeMath")
math_bump.operation = "MULTIPLY_ADD"
math_bump.location = (150, -350)
math_bump.inputs[1].default_value = 1.0
links.new(voronoi.outputs["Distance"], math_bump.inputs[0])

math_noise_amp = nodes.new("ShaderNodeMath")
math_noise_amp.operation = "MULTIPLY"
math_noise_amp.location = (-50, -380)
math_noise_amp.inputs[1].default_value = 0.15
links.new(noise_fine.outputs["Fac"], math_noise_amp.inputs[0])
links.new(math_noise_amp.outputs["Value"], math_bump.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (320, -300)
bump.inputs["Strength"].default_value = 0.85
bump.inputs["Distance"].default_value = 0.05
links.new(math_bump.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
