import bpy

# Clear existing material on ShaderBall or create a new one
mat = bpy.data.materials.new(name="FlakingSafetyPaintOverAluminum")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1200, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-1000, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# --- 1. Paint-Chip Mask (Voronoi + Noise) ---
chip_noise = nodes.new("ShaderNodeTexNoise")
chip_noise.location = (-750, 250)
chip_noise.inputs["Scale"].default_value = 9.0
chip_noise.inputs["Detail"].default_value = 8.0
chip_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], chip_noise.inputs["Vector"])

vec_mix = nodes.new("ShaderNodeMix")
vec_mix.data_type = 'VECTOR'
vec_mix.location = (-550, 350)
vec_mix.inputs[0].default_value = 0.12
links.new(mapping.outputs["Vector"], vec_mix.inputs[4])
links.new(chip_noise.outputs["Color"], vec_mix.inputs[5])

voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-350, 350)
voronoi.feature = 'F1'
voronoi.inputs["Scale"].default_value = 5.5
links.new(vec_mix.outputs[1], voronoi.inputs["Vector"])

mask_math = nodes.new("ShaderNodeMath")
mask_math.operation = 'ADD'
mask_math.location = (-150, 350)
links.new(voronoi.outputs["Distance"], mask_math.inputs[0])
links.new(chip_noise.outputs["Fac"], mask_math.inputs[1])

# Sharp ColorRamp for crisp paint-chip mask (0 = bare metal, 1 = yellow paint)
chip_ramp = nodes.new("ShaderNodeValToRGB")
chip_ramp.location = (50, 350)
chip_ramp.color_ramp.elements[0].position = 0.72
chip_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
chip_ramp.color_ramp.elements[1].position = 0.76
chip_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(mask_math.outputs["Value"], chip_ramp.inputs["Fac"])

# --- 2. Bare Scratched Aluminum ---
scratch_mapping = nodes.new("ShaderNodeMapping")
scratch_mapping.location = (-750, -250)
scratch_mapping.inputs["Scale"].default_value = (1.0, 28.0, 1.0)
links.new(mapping.outputs["Vector"], scratch_mapping.inputs["Vector"])

scratch_noise = nodes.new("ShaderNodeTexNoise")
scratch_noise.location = (-550, -250)
scratch_noise.inputs["Scale"].default_value = 18.0
scratch_noise.inputs["Detail"].default_value = 12.0
scratch_noise.inputs["Roughness"].default_value = 0.78
links.new(scratch_mapping.outputs["Vector"], scratch_noise.inputs["Vector"])

# Crisp scratch lines for visible aluminum scratches
scratch_ramp = nodes.new("ShaderNodeValToRGB")
scratch_ramp.location = (-350, -380)
scratch_ramp.color_ramp.elements[0].position = 0.42
scratch_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
scratch_ramp.color_ramp.elements[1].position = 0.58
scratch_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(scratch_noise.outputs["Fac"], scratch_ramp.inputs["Fac"])

metal_color_mix = nodes.new("ShaderNodeMix")
metal_color_mix.data_type = 'RGBA'
metal_color_mix.location = (-100, -220)
metal_color_mix.inputs[6].default_value = (0.72, 0.74, 0.77, 1.0)  # Base aluminum
metal_color_mix.inputs[7].default_value = (0.88, 0.90, 0.92, 1.0)  # Brighter scratch highlights
links.new(scratch_ramp.outputs["Color"], metal_color_mix.inputs[0])

metal_rough_ramp = nodes.new("ShaderNodeValToRGB")
metal_rough_ramp.location = (-100, -350)
metal_rough_ramp.color_ramp.elements[0].position = 0.0
metal_rough_ramp.color_ramp.elements[0].color = (0.16, 0.16, 0.16, 1.0)
metal_rough_ramp.color_ramp.elements[1].position = 1.0
metal_rough_ramp.color_ramp.elements[1].color = (0.38, 0.38, 0.38, 1.0)
links.new(scratch_ramp.outputs["Color"], metal_rough_ramp.inputs["Fac"])

# --- 3. Matte Yellow Industrial Safety Paint ---
paint_noise = nodes.new("ShaderNodeTexNoise")
paint_noise.location = (-550, 0)
paint_noise.inputs["Scale"].default_value = 12.0
paint_noise.inputs["Detail"].default_value = 6.0
paint_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], paint_noise.inputs["Vector"])

paint_color_mix = nodes.new("ShaderNodeMix")
paint_color_mix.data_type = 'RGBA'
paint_color_mix.location = (-300, 50)
paint_color_mix.inputs[6].default_value = (0.85, 0.56, 0.02, 1.0)  # Safety yellow
paint_color_mix.inputs[7].default_value = (0.68, 0.42, 0.01, 1.0)  # Slightly weathered yellow
links.new(paint_noise.outputs["Fac"], paint_color_mix.inputs[0])

paint_rough_ramp = nodes.new("ShaderNodeValToRGB")
paint_rough_ramp.location = (-300, -100)
paint_rough_ramp.color_ramp.elements[0].position = 0.2
paint_rough_ramp.color_ramp.elements[0].color = (0.55, 0.55, 0.55, 1.0)
paint_rough_ramp.color_ramp.elements[1].position = 0.8
paint_rough_ramp.color_ramp.elements[1].color = (0.74, 0.74, 0.74, 1.0)
links.new(paint_noise.outputs["Fac"], paint_rough_ramp.inputs["Fac"])

# --- 4. Mix Metal & Paint ---
base_color_mix = nodes.new("ShaderNodeMix")
base_color_mix.data_type = 'RGBA'
base_color_mix.location = (300, 150)
links.new(chip_ramp.outputs["Color"], base_color_mix.inputs[0])
links.new(metal_color_mix.outputs[2], base_color_mix.inputs[6])
links.new(paint_color_mix.outputs[2], base_color_mix.inputs[7])
links.new(base_color_mix.outputs[2], bsdf.inputs["Base Color"])

metallic_mix = nodes.new("ShaderNodeMix")
metallic_mix.data_type = 'FLOAT'
metallic_mix.location = (300, 0)
metallic_mix.inputs[2].default_value = 1.0
metallic_mix.inputs[3].default_value = 0.0
links.new(chip_ramp.outputs["Color"], metallic_mix.inputs[0])
links.new(metallic_mix.outputs[0], bsdf.inputs["Metallic"])

rough_mix = nodes.new("ShaderNodeMix")
rough_mix.data_type = 'FLOAT'
rough_mix.location = (300, -150)
links.new(chip_ramp.outputs["Color"], rough_mix.inputs[0])
links.new(metal_rough_ramp.outputs["Color"], rough_mix.inputs[2])
links.new(paint_rough_ramp.outputs["Color"], rough_mix.inputs[3])
links.new(rough_mix.outputs[0], bsdf.inputs["Roughness"])

# --- 5. Chipped-Edge & Scratch Bump ---
scratch_bump = nodes.new("ShaderNodeBump")
scratch_bump.location = (100, -350)
scratch_bump.inputs["Strength"].default_value = 0.35
scratch_bump.inputs["Distance"].default_value = 0.004
links.new(scratch_ramp.outputs["Color"], scratch_bump.inputs["Height"])

chip_bump = nodes.new("ShaderNodeBump")
chip_bump.location = (350, -350)
chip_bump.inputs["Strength"].default_value = 0.85
chip_bump.inputs["Distance"].default_value = 0.015
links.new(chip_ramp.outputs["Color"], chip_bump.inputs["Height"])
links.new(scratch_bump.outputs["Normal"], chip_bump.inputs["Normal"])
links.new(chip_bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
