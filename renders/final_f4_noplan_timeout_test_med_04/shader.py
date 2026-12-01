import bpy

# Create or get material
mat = bpy.data.materials.get("PumiceStone")
if mat is None:
    mat = bpy.data.materials.new(name="PumiceStone")

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Macro/Medium Noise Texture (overall stone undulation & color)
noise_macro = nodes.new(type="ShaderNodeTexNoise")
noise_macro.location = (-450, 300)
noise_macro.inputs["Scale"].default_value = 5.0
noise_macro.inputs["Detail"].default_value = 10.0
noise_macro.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_macro.inputs["Vector"])

# 2. Fine Gritty Noise Texture (micro mineral grain)
noise_fine = nodes.new(type="ShaderNodeTexNoise")
noise_fine.location = (-450, 0)
noise_fine.inputs["Scale"].default_value = 40.0
noise_fine.inputs["Detail"].default_value = 12.0
noise_fine.inputs["Roughness"].default_value = 0.78
links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

# 3. Voronoi Texture for vesicular pumice pores
voronoi_pores = nodes.new(type="ShaderNodeTexVoronoi")
voronoi_pores.location = (-450, -300)
voronoi_pores.feature = "F1"
voronoi_pores.inputs["Scale"].default_value = 26.0
voronoi_pores.inputs["Randomness"].default_value = 1.0
links.new(mapping.outputs["Vector"], voronoi_pores.inputs["Vector"])

# Shape pores with ColorRamp (dark pits, flat surrounding)
pore_ramp = nodes.new(type="ShaderNodeValToRGB")
pore_ramp.location = (-200, -300)
pore_ramp.color_ramp.elements[0].position = 0.05
pore_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pore_ramp.color_ramp.elements[1].position = 0.32
pore_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi_pores.outputs["Distance"], pore_ramp.inputs["Fac"])

# Combine macro noise and fine noise for surface height
mix_noise = nodes.new(type="ShaderNodeMix")
mix_noise.data_type = "FLOAT"
mix_noise.location = (-150, 100)
mix_noise.inputs["Factor"].default_value = 0.45
links.new(noise_macro.outputs["Fac"], mix_noise.inputs["A"])
links.new(noise_fine.outputs["Fac"], mix_noise.inputs["B"])

# Multiply combined noise with pore mask so pores carve into the stone
mix_height = nodes.new(type="ShaderNodeMix")
mix_height.data_type = "FLOAT"
mix_height.blend_type = "MULTIPLY"
mix_height.location = (80, -100)
mix_height.inputs["Factor"].default_value = 0.85
links.new(mix_noise.outputs["Result"], mix_height.inputs["A"])
links.new(pore_ramp.outputs["Color"], mix_height.inputs["B"])

# Bump node
bump = nodes.new(type="ShaderNodeBump")
bump.location = (340, -180)
bump.inputs["Strength"].default_value = 0.7
bump.inputs["Distance"].default_value = 0.025
links.new(mix_height.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Base Color Ramp (warm light gray pumice with darker recessed pores)
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (250, 260)
color_ramp.color_ramp.elements[0].position = 0.15
color_ramp.color_ramp.elements[0].color = (0.18, 0.17, 0.155, 1.0)
elem_mid = color_ramp.color_ramp.elements.new(0.45)
elem_mid.color = (0.42, 0.405, 0.38, 1.0)
color_ramp.color_ramp.elements[2].position = 0.85
color_ramp.color_ramp.elements[2].color = (0.62, 0.60, 0.565, 1.0)
links.new(mix_height.outputs["Result"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# High matte Roughness variation (0.84 - 0.98)
rough_ramp = nodes.new(type="ShaderNodeValToRGB")
rough_ramp.location = (250, 20)
rough_ramp.color_ramp.elements[0].position = 0.2
rough_ramp.color_ramp.elements[0].color = (0.84, 0.84, 0.84, 1.0)
rough_ramp.color_ramp.elements[1].position = 0.8
rough_ramp.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1.0)
links.new(noise_fine.outputs["Fac"], rough_ramp.inputs["Fac"])
links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
