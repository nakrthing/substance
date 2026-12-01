import bpy

# Create or replace material
mat_name = "Flaking_Safety_Yellow_Aluminum"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# 1. Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-1200, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-1000, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 2. Paint-Chip Mask (Noise-distorted Voronoi + sharp ColorRamp)
chip_noise = nodes.new(type="ShaderNodeTexNoise")
chip_noise.location = (-800, 300)
chip_noise.inputs["Scale"].default_value = 7.5
chip_noise.inputs["Detail"].default_value = 10.0
chip_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], chip_noise.inputs["Vector"])

# Mix Object Vector with Noise Color to warp Voronoi cell edges organically
vec_mix = nodes.new(type="ShaderNodeMix")
vec_mix.data_type = "VECTOR"
vec_mix.location = (-600, 250)
vec_mix.inputs["Factor"].default_value = 0.14
links.new(mapping.outputs["Vector"], vec_mix.inputs["A"])
links.new(chip_noise.outputs["Color"], vec_mix.inputs["B"])

voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-400, 250)
voronoi.feature = "F1"
voronoi.distance = "EUCLIDEAN"
voronoi.inputs["Scale"].default_value = 6.0
links.new(vec_mix.outputs["Result"], voronoi.inputs["Vector"])

chip_ramp = nodes.new(type="ShaderNodeValToRGB")
chip_ramp.location = (-180, 250)
# 0.0 = bare aluminum, 1.0 = yellow paint
chip_ramp.color_ramp.elements[0].position = 0.28
chip_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
chip_ramp.color_ramp.elements[1].position = 0.31
chip_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs["Distance"], chip_ramp.inputs["Fac"])

# 3. Bare Scratched Aluminum
scratch_map = nodes.new(type="ShaderNodeMapping")
scratch_map.location = (-800, -250)
scratch_map.inputs["Scale"].default_value = (18.0, 2.5, 18.0)
links.new(mapping.outputs["Vector"], scratch_map.inputs["Vector"])

scratch_noise = nodes.new(type="ShaderNodeTexNoise")
scratch_noise.location = (-600, -250)
scratch_noise.inputs["Scale"].default_value = 10.0
scratch_noise.inputs["Detail"].default_value = 12.0
scratch_noise.inputs["Roughness"].default_value = 0.72
links.new(scratch_map.outputs["Vector"], scratch_noise.inputs["Vector"])

scratch_ramp = nodes.new(type="ShaderNodeValToRGB")
scratch_ramp.location = (-400, -250)
scratch_ramp.color_ramp.elements[0].position = 0.42
scratch_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
scratch_ramp.color_ramp.elements[1].position = 0.68
scratch_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(scratch_noise.outputs["Fac"], scratch_ramp.inputs["Fac"])

# Aluminum Color (bright silver to slightly darker scratch)
alu_col_mix = nodes.new(type="ShaderNodeMix")
alu_col_mix.data_type = "RGBA"
alu_col_mix.location = (-180, -150)
alu_col_mix.inputs["A"].default_value = (0.78, 0.80, 0.82, 1.0)
alu_col_mix.inputs["B"].default_value = (0.55, 0.57, 0.60, 1.0)
links.new(scratch_ramp.outputs["Color"], alu_col_mix.inputs["Factor"])

# Aluminum Roughness (glossy 0.16 to 0.34 in scratches)
alu_rough_mix = nodes.new(type="ShaderNodeMix")
alu_rough_mix.data_type = "FLOAT"
alu_rough_mix.location = (-180, -320)
alu_rough_mix.inputs["A"].default_value = 0.16
alu_rough_mix.inputs["B"].default_value = 0.34
links.new(scratch_ramp.outputs["Color"], alu_rough_mix.inputs["Factor"])

# 4. Yellow Industrial Safety Paint
paint_noise = nodes.new(type="ShaderNodeTexNoise")
paint_noise.location = (-600, 40)
paint_noise.inputs["Scale"].default_value = 14.0
paint_noise.inputs["Detail"].default_value = 8.0
paint_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], paint_noise.inputs["Vector"])

paint_col_mix = nodes.new(type="ShaderNodeMix")
paint_col_mix.data_type = "RGBA"
paint_col_mix.location = (-180, 40)
paint_col_mix.inputs["A"].default_value = (0.86, 0.58, 0.02, 1.0)
paint_col_mix.inputs["B"].default_value = (0.70, 0.44, 0.015, 1.0)
links.new(paint_noise.outputs["Fac"], paint_col_mix.inputs["Factor"])

# Paint Roughness (matte 0.58 to 0.72)
paint_rough_mix = nodes.new(type="ShaderNodeMix")
paint_rough_mix.data_type = "FLOAT"
paint_rough_mix.location = (-180, -50)
paint_rough_mix.inputs["A"].default_value = 0.58
paint_rough_mix.inputs["B"].default_value = 0.72
links.new(paint_noise.outputs["Fac"], paint_rough_mix.inputs["Factor"])

# 5. Combine Aluminum & Paint via chip_mask
final_col = nodes.new(type="ShaderNodeMix")
final_col.data_type = "RGBA"
final_col.location = (200, 180)
links.new(chip_ramp.outputs["Color"], final_col.inputs["Factor"])
links.new(alu_col_mix.outputs["Result"], final_col.inputs["A"])
links.new(paint_col_mix.outputs["Result"], final_col.inputs["B"])
links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])

final_metallic = nodes.new(type="ShaderNodeMix")
final_metallic.data_type = "FLOAT"
final_metallic.location = (200, 20)
final_metallic.inputs["A"].default_value = 1.0  # Bare aluminum
final_metallic.inputs["B"].default_value = 0.0  # Dielectric paint
links.new(chip_ramp.outputs["Color"], final_metallic.inputs["Factor"])
links.new(final_metallic.outputs["Result"], bsdf.inputs["Metallic"])

final_rough = nodes.new(type="ShaderNodeMix")
final_rough.data_type = "FLOAT"
final_rough.location = (200, -140)
links.new(chip_ramp.outputs["Color"], final_rough.inputs["Factor"])
links.new(alu_rough_mix.outputs["Result"], final_rough.inputs["A"])
links.new(paint_rough_mix.outputs["Result"], final_rough.inputs["B"])
links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])

# 6. Chipped-Edge Bump (paint thickness + fine scratches)
bump_mix = nodes.new(type="ShaderNodeMath")
bump_mix.operation = "MULTIPLY_ADD"
bump_mix.location = (200, -320)
bump_mix.inputs[1].default_value = 1.0
links.new(chip_ramp.outputs["Color"], bump_mix.inputs[0])

scratch_scale = nodes.new(type="ShaderNodeMath")
scratch_scale.operation = "MULTIPLY"
scratch_scale.location = (20, -380)
scratch_scale.inputs[1].default_value = 0.08
links.new(scratch_ramp.outputs["Color"], scratch_scale.inputs[0])
links.new(scratch_scale.outputs["Value"], bump_mix.inputs[2])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (400, -300)
bump.inputs["Strength"].default_value = 0.5
bump.inputs["Distance"].default_value = 0.004
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
