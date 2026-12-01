import bpy

# Clear or create material
mat_name = "LichenLimestoneCliff"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (950, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (650, 0)
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Specular IOR Level"].default_value = 0.35
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# Step 1: Z-compressed Mapping for horizontal sedimentary bands
mapping_sed = nodes.new("ShaderNodeMapping")
mapping_sed.location = (-800, 250)
mapping_sed.inputs["Scale"].default_value = (1.0, 1.0, 6.5)
links.new(tex_coord.outputs["Object"], mapping_sed.inputs["Vector"])

# Step 2: Limestone Base (sedimentary bands + subtle mineral veins)
noise_sed = nodes.new("ShaderNodeTexNoise")
noise_sed.location = (-580, 250)
noise_sed.inputs["Scale"].default_value = 3.2
noise_sed.inputs["Detail"].default_value = 8.0
noise_sed.inputs["Roughness"].default_value = 0.65
noise_sed.inputs["Distortion"].default_value = 0.35
links.new(mapping_sed.outputs["Vector"], noise_sed.inputs["Vector"])

ramp_stone = nodes.new("ShaderNodeValToRGB")
ramp_stone.location = (-340, 250)
ramp_stone.color_ramp.interpolation = "B_SPLINE"
e0 = ramp_stone.color_ramp.elements[0]
e0.position = 0.22
e0.color = (0.36, 0.32, 0.26, 1.0)  # Darker mineral vein
e1 = ramp_stone.color_ramp.elements[1]
e1.position = 0.78
e1.color = (0.76, 0.71, 0.61, 1.0)  # Pale beige limestone
e_mid = ramp_stone.color_ramp.elements.new(0.50)
e_mid.color = (0.61, 0.56, 0.47, 1.0)
links.new(noise_sed.outputs["Fac"], ramp_stone.inputs["Fac"])

# Step 3: Lichen Colonies (Voronoi perturbed by Noise, sharpened by ColorRamp)
noise_perturb = nodes.new("ShaderNodeTexNoise")
noise_perturb.location = (-800, -150)
noise_perturb.inputs["Scale"].default_value = 6.0
noise_perturb.inputs["Detail"].default_value = 5.0
noise_perturb.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_perturb.inputs["Vector"])

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-580, -150)
mix_vec.inputs[0].default_value = 0.28  # Factor
links.new(tex_coord.outputs["Object"], mix_vec.inputs[4])  # Vector A
links.new(noise_perturb.outputs["Color"], mix_vec.inputs[5])  # Vector B

voronoi_lichen = nodes.new("ShaderNodeTexVoronoi")
voronoi_lichen.location = (-360, -150)
voronoi_lichen.feature = "F1"
voronoi_lichen.inputs["Scale"].default_value = 5.5
voronoi_lichen.inputs["Randomness"].default_value = 0.85
links.new(mix_vec.outputs[1], voronoi_lichen.inputs["Vector"])  # Vector Result

ramp_lichen_mask = nodes.new("ShaderNodeValToRGB")
ramp_lichen_mask.location = (-140, -150)
ramp_lichen_mask.color_ramp.elements[0].position = 0.29
ramp_lichen_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)  # Lichen colony
ramp_lichen_mask.color_ramp.elements[1].position = 0.40
ramp_lichen_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)  # Bare stone
links.new(voronoi_lichen.outputs["Distance"], ramp_lichen_mask.inputs["Fac"])

# Powdery yellow-green lichen color variation + high-freq powdery texture
noise_lichen_col = nodes.new("ShaderNodeTexNoise")
noise_lichen_col.location = (-360, -380)
noise_lichen_col.inputs["Scale"].default_value = 22.0
noise_lichen_col.inputs["Detail"].default_value = 8.0
noise_lichen_col.inputs["Roughness"].default_value = 0.75
links.new(tex_coord.outputs["Object"], noise_lichen_col.inputs["Vector"])

ramp_lichen_col = nodes.new("ShaderNodeValToRGB")
ramp_lichen_col.location = (-140, -380)
ramp_lichen_col.color_ramp.elements[0].position = 0.28
ramp_lichen_col.color_ramp.elements[0].color = (0.26, 0.37, 0.12, 1.0)  # Olive green
ramp_lichen_col.color_ramp.elements[1].position = 0.72
ramp_lichen_col.color_ramp.elements[1].color = (0.64, 0.72, 0.28, 1.0)  # Bright powdery yellow-green
links.new(noise_lichen_col.outputs["Fac"], ramp_lichen_col.inputs["Fac"])

# Blend limestone and lichen
mix_base_color = nodes.new("ShaderNodeMix")
mix_base_color.data_type = "RGBA"
mix_base_color.location = (180, 150)
links.new(ramp_lichen_mask.outputs["Color"], mix_base_color.inputs[0])  # Factor
links.new(ramp_stone.outputs["Color"], mix_base_color.inputs[6])       # Color A (stone)
links.new(ramp_lichen_col.outputs["Color"], mix_base_color.inputs[7])  # Color B (lichen)
links.new(mix_base_color.outputs[2], bsdf.inputs["Base Color"])

# Step 4: Roughness (matte stone 0.72-0.86, powdery lichen 0.90-0.98)
noise_grit = nodes.new("ShaderNodeTexNoise")
noise_grit.location = (-360, -600)
noise_grit.inputs["Scale"].default_value = 55.0
noise_grit.inputs["Detail"].default_value = 12.0
noise_grit.inputs["Roughness"].default_value = 0.80
links.new(tex_coord.outputs["Object"], noise_grit.inputs["Vector"])

ramp_rough = nodes.new("ShaderNodeValToRGB")
ramp_rough.location = (-140, -600)
ramp_rough.color_ramp.elements[0].position = 0.2
ramp_rough.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1.0)
ramp_rough.color_ramp.elements[1].position = 0.8
ramp_rough.color_ramp.elements[1].color = (0.86, 0.86, 0.86, 1.0)
links.new(noise_grit.outputs["Fac"], ramp_rough.inputs["Fac"])

ramp_lichen_rough = nodes.new("ShaderNodeValToRGB")
ramp_lichen_rough.location = (-140, -800)
ramp_lichen_rough.color_ramp.elements[0].position = 0.25
ramp_lichen_rough.color_ramp.elements[0].color = (0.90, 0.90, 0.90, 1.0)
ramp_lichen_rough.color_ramp.elements[1].position = 0.75
ramp_lichen_rough.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1.0)
links.new(noise_lichen_col.outputs["Fac"], ramp_lichen_rough.inputs["Fac"])

mix_rough = nodes.new("ShaderNodeMix")
mix_rough.data_type = "FLOAT"
mix_rough.location = (180, -150)
links.new(ramp_lichen_mask.outputs["Color"], mix_rough.inputs[0])       # Factor
links.new(ramp_rough.outputs["Color"], mix_rough.inputs[2])             # Float A (stone)
links.new(ramp_lichen_rough.outputs["Color"], mix_rough.inputs[3])      # Float B (powdery lichen)
links.new(mix_rough.outputs[0], bsdf.inputs["Roughness"])

# Multi-scale Bump: macro sedimentary + sharper micro grit + powdery lichen crust
math_bump1 = nodes.new("ShaderNodeMath")
math_bump1.operation = "MULTIPLY_ADD"
math_bump1.location = (180, -380)
math_bump1.inputs[1].default_value = 0.45
links.new(noise_sed.outputs["Fac"], math_bump1.inputs[0])
links.new(noise_grit.outputs["Fac"], math_bump1.inputs[2])

# Modulate lichen crust height with powdery noise
math_lichen_powder = nodes.new("ShaderNodeMath")
math_lichen_powder.operation = "MULTIPLY"
math_lichen_powder.location = (180, -560)
links.new(ramp_lichen_mask.outputs["Color"], math_lichen_powder.inputs[0])
links.new(noise_lichen_col.outputs["Fac"], math_lichen_powder.inputs[1])

math_bump2 = nodes.new("ShaderNodeMath")
math_bump2.operation = "MULTIPLY_ADD"
math_bump2.location = (360, -380)
math_bump2.inputs[1].default_value = 0.48
links.new(math_lichen_powder.outputs["Value"], math_bump2.inputs[0])
links.new(math_bump1.outputs["Value"], math_bump2.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (450, -200)
bump.inputs["Strength"].default_value = 0.85
bump.inputs["Distance"].default_value = 0.025
links.new(math_bump2.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
