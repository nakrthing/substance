import bpy

# Create or get material
mat_name = "LacqueredWalnutBrassMarquetry"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output and Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Coat Roughness"].default_value = 0.025
bsdf.inputs["Coat IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# --- 1. WALNUT WOOD GRAIN ---
wood_map = nodes.new("ShaderNodeMapping")
wood_map.location = (-700, 250)
wood_map.inputs["Scale"].default_value = (1.5, 8.0, 1.5)
links.new(tex_coord.outputs["Object"], wood_map.inputs["Vector"])

wood_noise = nodes.new("ShaderNodeTexNoise")
wood_noise.location = (-500, 350)
wood_noise.inputs["Scale"].default_value = 4.0
wood_noise.inputs["Detail"].default_value = 6.0
wood_noise.inputs["Roughness"].default_value = 0.65
links.new(wood_map.outputs["Vector"], wood_noise.inputs["Vector"])

# Mix noise into vector for organic grain distortion
wood_vec_mix = nodes.new("ShaderNodeMix")
wood_vec_mix.data_type = "VECTOR"
wood_vec_mix.location = (-300, 250)
wood_vec_mix.inputs["Factor"].default_value = 0.12
links.new(wood_map.outputs["Vector"], wood_vec_mix.inputs["A"])
links.new(wood_noise.outputs["Color"], wood_vec_mix.inputs["B"])

wood_wave = nodes.new("ShaderNodeTexWave")
wood_wave.location = (-100, 250)
wood_wave.wave_type = "RINGS"
wood_wave.rings_direction = "Y"
wood_wave.wave_profile = "SIN"
wood_wave.inputs["Scale"].default_value = 4.5
wood_wave.inputs["Distortion"].default_value = 5.5
wood_wave.inputs["Detail"].default_value = 4.0
wood_wave.inputs["Detail Scale"].default_value = 2.0
links.new(wood_vec_mix.outputs["Result"], wood_wave.inputs["Vector"])

# Walnut Color Ramp
wood_ramp = nodes.new("ShaderNodeValToRGB")
wood_ramp.location = (120, 250)
cr = wood_ramp.color_ramp
cr.elements[0].position = 0.15
cr.elements[0].color = (0.025, 0.010, 0.004, 1.0)  # Deep dark walnut
e1 = cr.elements.new(0.5)
e1.color = (0.075, 0.032, 0.012, 1.0)  # Rich medium walnut
cr.elements[2].position = 0.88
cr.elements[2].color = (0.145, 0.068, 0.028, 1.0)  # Warm walnut highlight
links.new(wood_wave.outputs["Fac"], wood_ramp.inputs["Fac"])

# --- 2. BRASS MARQUETRY MASK ---
inlay_map = nodes.new("ShaderNodeMapping")
inlay_map.location = (-700, -150)
inlay_map.inputs["Scale"].default_value = (1.2, 1.2, 1.2)
inlay_map.inputs["Rotation"].default_value = (0.0, 0.0, 0.785398)  # 45 deg geometric pattern
links.new(tex_coord.outputs["Object"], inlay_map.inputs["Vector"])

brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-450, -150)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs["Scale"].default_value = 2.5
brick.inputs["Mortar Size"].default_value = 0.045
brick.inputs["Mortar Smooth"].default_value = 0.0
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.25
links.new(inlay_map.outputs["Vector"], brick.inputs["Vector"])

# Crisp mask: 1.0 = Brass Inlay (Mortar), 0.0 = Walnut Wood
mask_ramp = nodes.new("ShaderNodeValToRGB")
mask_ramp.location = (-200, -150)
mask_ramp.color_ramp.elements[0].position = 0.45
mask_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
mask_ramp.color_ramp.elements[1].position = 0.55
mask_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(brick.outputs["Fac"], mask_ramp.inputs["Fac"])

# --- 3. BLEND WOOD & BRASS ---
# Base Color
color_mix = nodes.new("ShaderNodeMix")
color_mix.data_type = "RGBA"
color_mix.location = (380, 200)
color_mix.inputs["B"].default_value = (0.92, 0.72, 0.28, 1.0)  # Bright heirloom brass
links.new(mask_ramp.outputs["Color"], color_mix.inputs["Factor"])
links.new(wood_ramp.outputs["Color"], color_mix.inputs["A"])
links.new(color_mix.outputs["Result"], bsdf.inputs["Base Color"])

# Metallic (0 for wood, 1 for brass)
links.new(mask_ramp.outputs["Color"], bsdf.inputs["Metallic"])

# Roughness (wood under lacquer ~0.18, polished brass ~0.15)
rough_mix = nodes.new("ShaderNodeMix")
rough_mix.data_type = "FLOAT"
rough_mix.location = (380, 0)
rough_mix.inputs["A"].default_value = 0.18
rough_mix.inputs["B"].default_value = 0.15
links.new(mask_ramp.outputs["Color"], rough_mix.inputs["Factor"])
links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

# Coat Weight (1.0 high-gloss lacquer over wood, 0.0 over bare brass)
coat_inv = nodes.new("ShaderNodeMath")
coat_inv.operation = "SUBTRACT"
coat_inv.location = (380, -160)
coat_inv.inputs[0].default_value = 1.0
links.new(mask_ramp.outputs["Color"], coat_inv.inputs[1])
links.new(coat_inv.outputs["Value"], bsdf.inputs["Coat Weight"])

# --- 4. GRAIN & SEAM BUMP ---
# Subtle grain bump masked out where brass is
grain_mask = nodes.new("ShaderNodeMath")
grain_mask.operation = "MULTIPLY"
grain_mask.location = (120, -320)
links.new(wood_wave.outputs["Fac"], grain_mask.inputs[0])
links.new(coat_inv.outputs["Value"], grain_mask.inputs[1])

grain_bump = nodes.new("ShaderNodeBump")
grain_bump.location = (280, -320)
grain_bump.inputs["Strength"].default_value = 0.06
grain_bump.inputs["Distance"].default_value = 0.002
links.new(grain_mask.outputs["Value"], grain_bump.inputs["Height"])

# Seam bump along the brass inlay edges
seam_bump = nodes.new("ShaderNodeBump")
seam_bump.location = (440, -320)
seam_bump.inputs["Strength"].default_value = 0.20
seam_bump.inputs["Distance"].default_value = 0.003
links.new(mask_ramp.outputs["Color"], seam_bump.inputs["Height"])
links.new(grain_bump.outputs["Normal"], seam_bump.inputs["Normal"])
links.new(seam_bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
