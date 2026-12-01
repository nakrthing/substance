import bpy

# Create or replace material
mat_name = "Porous_Pumice_Stone"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (650, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (350, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates (Object space)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# Macro Noise Texture (overall volcanic color & surface undulation)
noise_macro = nodes.new("ShaderNodeTexNoise")
noise_macro.location = (-750, 260)
noise_macro.inputs["Scale"].default_value = 3.5
noise_macro.inputs["Detail"].default_value = 8.0
noise_macro.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_macro.inputs["Vector"])

# Large Vesicular Pits Noise (distinct larger pumice cavities)
noise_large_pits = nodes.new("ShaderNodeTexNoise")
noise_large_pits.location = (-750, 20)
noise_large_pits.inputs["Scale"].default_value = 15.0
noise_large_pits.inputs["Detail"].default_value = 7.0
noise_large_pits.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_large_pits.inputs["Vector"])

# Medium/Fine Porous Noise Texture (secondary vesicular pitting)
noise_pores = nodes.new("ShaderNodeTexNoise")
noise_pores.location = (-750, -200)
noise_pores.inputs["Scale"].default_value = 42.0
noise_pores.inputs["Detail"].default_value = 10.0
noise_pores.inputs["Roughness"].default_value = 0.75
links.new(tex_coord.outputs["Object"], noise_pores.inputs["Vector"])

# Micro Grit Noise Texture (fine volcanic grain)
noise_grit = nodes.new("ShaderNodeTexNoise")
noise_grit.location = (-750, -420)
noise_grit.inputs["Scale"].default_value = 150.0
noise_grit.inputs["Detail"].default_value = 10.0
noise_grit.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], noise_grit.inputs["Vector"])

# Large Pit Mask: sharp threshold for distinct deep cavities (0 = pit, 1 = surface)
large_pit_ramp = nodes.new("ShaderNodeValToRGB")
large_pit_ramp.location = (-480, 20)
large_pit_ramp.color_ramp.elements[0].position = 0.37
large_pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
large_pit_ramp.color_ramp.elements[1].position = 0.49
large_pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_large_pits.outputs["Fac"], large_pit_ramp.inputs["Fac"])

# Fine Pore Mask: sharpen medium/fine noise
pore_ramp = nodes.new("ShaderNodeValToRGB")
pore_ramp.location = (-480, -200)
pore_ramp.color_ramp.elements[0].position = 0.35
pore_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pore_ramp.color_ramp.elements[1].position = 0.52
pore_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_pores.outputs["Fac"], pore_ramp.inputs["Fac"])

# Combine Large Pits and Fine Pores (Multiply so either creates a dark pit)
combined_pores = nodes.new("ShaderNodeMath")
combined_pores.operation = "MULTIPLY"
combined_pores.location = (-230, -90)
links.new(large_pit_ramp.outputs["Color"], combined_pores.inputs[0])
links.new(pore_ramp.outputs["Color"], combined_pores.inputs[1])

# Macro Albedo ColorRamp (muted gray-beige volcanic pumice with stronger contrast)
macro_ramp = nodes.new("ShaderNodeValToRGB")
macro_ramp.location = (-480, 260)
macro_ramp.color_ramp.elements[0].position = 0.25
macro_ramp.color_ramp.elements[0].color = (0.24, 0.22, 0.20, 1.0)  # darker warm ash
macro_ramp.color_ramp.elements[1].position = 0.75
macro_ramp.color_ramp.elements[1].color = (0.48, 0.45, 0.40, 1.0)  # lighter gray-beige
links.new(noise_macro.outputs["Fac"], macro_ramp.inputs["Fac"])

# Cavity/Pit darkening: deep shadows inside pores
pore_tint = nodes.new("ShaderNodeValToRGB")
pore_tint.location = (-50, 80)
pore_tint.color_ramp.elements[0].position = 0.0
pore_tint.color_ramp.elements[0].color = (0.18, 0.17, 0.15, 1.0)  # deep darkened pit interior
pore_tint.color_ramp.elements[1].position = 1.0
pore_tint.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(combined_pores.outputs["Value"], pore_tint.inputs["Fac"])

mix_albedo = nodes.new("ShaderNodeMix")
mix_albedo.data_type = "RGBA"
mix_albedo.blend_type = "MULTIPLY"
mix_albedo.location = (140, 160)
mix_albedo.inputs[0].default_value = 0.95  # Factor
links.new(macro_ramp.outputs["Color"], mix_albedo.inputs[6])  # A
links.new(pore_tint.outputs["Color"], mix_albedo.inputs[7])   # B
links.new(mix_albedo.outputs[2], bsdf.inputs["Base Color"])

# Roughness variation: high matte (0.72 - 0.98) with pits ultra-matte and ridges slightly less rough
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (100, -120)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.98  # pits (0) -> 0.98
rough_map.inputs["To Max"].default_value = 0.72  # ridges (1) -> 0.72
links.new(combined_pores.outputs["Value"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Bump Height: combine deep pores, macro undulation, and micro grit
bump_add1 = nodes.new("ShaderNodeMath")
bump_add1.operation = "MULTIPLY_ADD"
bump_add1.location = (-50, -320)
bump_add1.inputs[1].default_value = 0.35
links.new(noise_macro.outputs["Fac"], bump_add1.inputs[0])
links.new(combined_pores.outputs["Value"], bump_add1.inputs[2])

bump_add2 = nodes.new("ShaderNodeMath")
bump_add2.operation = "MULTIPLY_ADD"
bump_add2.location = (100, -320)
bump_add2.inputs[1].default_value = 0.15
links.new(noise_grit.outputs["Fac"], bump_add2.inputs[0])
links.new(bump_add1.outputs["Value"], bump_add2.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (230, -320)
bump.inputs["Strength"].default_value = 0.95
bump.inputs["Distance"].default_value = 0.06
links.new(bump_add2.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
