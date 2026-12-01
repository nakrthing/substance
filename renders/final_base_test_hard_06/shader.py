import bpy

obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise ValueError("Object 'ShaderBall' not found")

mat = bpy.data.materials.new(name="FlakingSafetyPaintOverAluminum")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# --- Paint Chip Mask (Voronoi + Noise) ---
chip_noise = nodes.new(type="ShaderNodeTexNoise")
chip_noise.location = (-750, 300)
chip_noise.inputs["Scale"].default_value = 5.0
chip_noise.inputs["Detail"].default_value = 10.0
chip_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], chip_noise.inputs["Vector"])

chip_voronoi = nodes.new(type="ShaderNodeTexVoronoi")
chip_voronoi.location = (-750, 50)
chip_voronoi.feature = "F1"
chip_voronoi.inputs["Scale"].default_value = 6.5
links.new(tex_coord.outputs["Object"], chip_voronoi.inputs["Vector"])

chip_mix = nodes.new(type="ShaderNodeMix")
chip_mix.data_type = "FLOAT"
chip_mix.location = (-500, 200)
chip_mix.inputs[0].default_value = 0.45
links.new(chip_voronoi.outputs["Distance"], chip_mix.inputs[2])
links.new(chip_noise.outputs["Fac"], chip_mix.inputs[3])

chip_ramp = nodes.new(type="ShaderNodeValToRGB")
chip_ramp.location = (-250, 200)
chip_ramp.color_ramp.elements[0].position = 0.41
chip_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
chip_ramp.color_ramp.elements[1].position = 0.44
chip_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(chip_mix.outputs[0], chip_ramp.inputs["Fac"])

# --- Scratched Aluminum ---
scratch_map = nodes.new(type="ShaderNodeMapping")
scratch_map.location = (-750, -250)
scratch_map.inputs["Scale"].default_value = (2.0, 35.0, 2.0)
links.new(tex_coord.outputs["Object"], scratch_map.inputs["Vector"])

scratch_noise = nodes.new(type="ShaderNodeTexNoise")
scratch_noise.location = (-500, -250)
scratch_noise.inputs["Scale"].default_value = 8.0
scratch_noise.inputs["Detail"].default_value = 12.0
scratch_noise.inputs["Roughness"].default_value = 0.7
links.new(scratch_map.outputs["Vector"], scratch_noise.inputs["Vector"])

scratch_ramp = nodes.new(type="ShaderNodeValToRGB")
scratch_ramp.location = (-250, -250)
scratch_ramp.color_ramp.elements[0].position = 0.55
scratch_ramp.color_ramp.elements[0].color = (0.20, 0.20, 0.20, 1.0)
scratch_ramp.color_ramp.elements[1].position = 0.72
scratch_ramp.color_ramp.elements[1].color = (0.38, 0.38, 0.38, 1.0)
links.new(scratch_noise.outputs["Fac"], scratch_ramp.inputs["Fac"])

# --- Yellow Industrial Safety Paint ---
paint_noise = nodes.new(type="ShaderNodeTexNoise")
paint_noise.location = (-500, 480)
paint_noise.inputs["Scale"].default_value = 12.0
paint_noise.inputs["Detail"].default_value = 6.0
links.new(tex_coord.outputs["Object"], paint_noise.inputs["Vector"])

paint_color_ramp = nodes.new(type="ShaderNodeValToRGB")
paint_color_ramp.location = (-250, 480)
paint_color_ramp.color_ramp.elements[0].position = 0.3
paint_color_ramp.color_ramp.elements[0].color = (0.78, 0.48, 0.01, 1.0)
paint_color_ramp.color_ramp.elements[1].position = 0.7
paint_color_ramp.color_ramp.elements[1].color = (0.92, 0.62, 0.03, 1.0)
links.new(paint_noise.outputs["Fac"], paint_color_ramp.inputs["Fac"])

# --- Combine Base Color ---
color_mix = nodes.new(type="ShaderNodeMix")
color_mix.data_type = "RGBA"
color_mix.location = (150, 300)
color_mix.inputs[6].default_value = (0.72, 0.75, 0.78, 1.0)  # Bare aluminum
links.new(chip_ramp.outputs["Color"], color_mix.inputs[0])
links.new(paint_color_ramp.outputs["Color"], color_mix.inputs[7])
links.new(color_mix.outputs[2], bsdf.inputs["Base Color"])

# --- Combine Metallic (1.0 for aluminum, 0.0 for paint) ---
metallic_mix = nodes.new(type="ShaderNodeMix")
metallic_mix.data_type = "FLOAT"
metallic_mix.location = (150, 100)
metallic_mix.inputs[2].default_value = 1.0
metallic_mix.inputs[3].default_value = 0.0
links.new(chip_ramp.outputs["Color"], metallic_mix.inputs[0])
links.new(metallic_mix.outputs[0], bsdf.inputs["Metallic"])

# --- Combine Roughness (glossy scratched metal vs matte paint) ---
roughness_mix = nodes.new(type="ShaderNodeMix")
roughness_mix.data_type = "FLOAT"
roughness_mix.location = (150, -100)
roughness_mix.inputs[3].default_value = 0.68  # Matte paint
links.new(chip_ramp.outputs["Color"], roughness_mix.inputs[0])
links.new(scratch_ramp.outputs["Color"], roughness_mix.inputs[2])
links.new(roughness_mix.outputs[0], bsdf.inputs["Roughness"])

# --- Bump (Scratches + Chipped Paint Edge) ---
scratch_bump = nodes.new(type="ShaderNodeBump")
scratch_bump.location = (150, -300)
scratch_bump.inputs["Strength"].default_value = 0.12
scratch_bump.inputs["Distance"].default_value = 0.002
links.new(scratch_ramp.outputs["Color"], scratch_bump.inputs["Height"])

chip_bump = nodes.new(type="ShaderNodeBump")
chip_bump.location = (350, -250)
chip_bump.inputs["Strength"].default_value = 0.45
chip_bump.inputs["Distance"].default_value = 0.006
links.new(chip_ramp.outputs["Color"], chip_bump.inputs["Height"])
links.new(scratch_bump.outputs["Normal"], chip_bump.inputs["Normal"])
links.new(chip_bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
