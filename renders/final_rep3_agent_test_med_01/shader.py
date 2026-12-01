import bpy

# Create or replace material
mat_name = "VinylCheckerboardTiles"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Coat Weight"].default_value = 0.25
bsdf.inputs["Coat Roughness"].default_value = 0.12
bsdf.inputs["Coat IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Checkerboard pattern (Scale 2.0 -> 0.5x0.5 tiles)
checker = nodes.new("ShaderNodeTexChecker")
checker.location = (-450, 200)
checker.inputs["Scale"].default_value = 2.0
# Classic black and cream vinyl colors
checker.inputs["Color1"].default_value = (0.025, 0.025, 0.028, 1.0)  # Deep vinyl black
checker.inputs["Color2"].default_value = (0.76, 0.71, 0.58, 1.0)     # Warm cream vinyl
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])

# Tile seam / grout mask aligned with Checker (Brick Width/Height = 0.5, Offset = 0.0)
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-450, -150)
brick.offset = 0.0
brick.squash = 1.0
brick.inputs["Scale"].default_value = 1.0
brick.inputs["Mortar Size"].default_value = 0.012
brick.inputs["Mortar Smooth"].default_value = 0.25
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.5
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Subtle surface noise for vinyl color variation & micro-scuffs
noise_wear = nodes.new("ShaderNodeTexNoise")
noise_wear.location = (-450, -450)
noise_wear.inputs["Scale"].default_value = 6.0
noise_wear.inputs["Detail"].default_value = 6.0
noise_wear.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_wear.inputs["Vector"])

# Fine vinyl grain noise
noise_grain = nodes.new("ShaderNodeTexNoise")
noise_grain.location = (-450, -700)
noise_grain.inputs["Scale"].default_value = 45.0
noise_grain.inputs["Detail"].default_value = 4.0
noise_grain.inputs["Roughness"].default_value = 0.5
links.new(mapping.outputs["Vector"], noise_grain.inputs["Vector"])

# Mix subtle color variation into checkerboard
color_var_mix = nodes.new("ShaderNodeMix")
color_var_mix.data_type = "RGBA"
color_var_mix.blend_type = "MULTIPLY"
color_var_mix.location = (-150, 220)
color_var_mix.inputs["Factor"].default_value = 0.12
links.new(checker.outputs["Color"], color_var_mix.inputs["A"])
links.new(noise_wear.outputs["Color"], color_var_mix.inputs["B"])

# Mix grout/seam color (dark dusty gray) using Brick Fac
grout_mix = nodes.new("ShaderNodeMix")
grout_mix.data_type = "RGBA"
grout_mix.location = (100, 220)
grout_mix.inputs["B"].default_value = (0.08, 0.075, 0.07, 1.0)
links.new(brick.outputs["Fac"], grout_mix.inputs["Factor"])
links.new(color_var_mix.outputs["Result"], grout_mix.inputs["A"])
links.new(grout_mix.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness: 0.22 - 0.36 on vinyl tiles, 0.68 in seams
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (-150, -100)
rough_map.inputs["From Min"].default_value = 0.25
rough_map.inputs["From Max"].default_value = 0.75
rough_map.inputs["To Min"].default_value = 0.22
rough_map.inputs["To Max"].default_value = 0.36
links.new(noise_wear.outputs["Fac"], rough_map.inputs["Value"])

rough_seam_mix = nodes.new("ShaderNodeMix")
rough_seam_mix.data_type = "FLOAT"
rough_seam_mix.location = (100, -100)
rough_seam_mix.inputs["B"].default_value = 0.68
links.new(brick.outputs["Fac"], rough_seam_mix.inputs["Factor"])
links.new(rough_map.outputs["Result"], rough_seam_mix.inputs["A"])
links.new(rough_seam_mix.outputs["Result"], bsdf.inputs["Roughness"])

# Bump: combine tile seam depression + subtle vinyl grain
seam_invert = nodes.new("ShaderNodeMath")
seam_invert.operation = "MULTIPLY"
seam_invert.location = (-150, -380)
seam_invert.inputs[1].default_value = -1.0
links.new(brick.outputs["Fac"], seam_invert.inputs[0])

grain_scale = nodes.new("ShaderNodeMath")
grain_scale.operation = "MULTIPLY"
grain_scale.location = (-150, -560)
grain_scale.inputs[1].default_value = 0.08
links.new(noise_grain.outputs["Fac"], grain_scale.inputs[0])

bump_add = nodes.new("ShaderNodeMath")
bump_add.operation = "ADD"
bump_add.location = (100, -450)
links.new(seam_invert.outputs["Value"], bump_add.inputs[0])
links.new(grain_scale.outputs["Value"], bump_add.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (330, -350)
bump.inputs["Strength"].default_value = 0.18
bump.inputs["Distance"].default_value = 0.005
links.new(bump_add.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
