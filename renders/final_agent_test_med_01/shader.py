import bpy

# Get target object
obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise RuntimeError("Object 'ShaderBall' not found")

# Create or get material
mat_name = "CheckerboardVinyl"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)
mat.use_nodes = True

nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (700, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (400, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate (UV for clean square tiles without 3D warping) & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

# Checker Texture (Black and Cream)
tile_scale = 8.0
checker = nodes.new(type="ShaderNodeTexChecker")
checker.location = (-550, 250)
checker.inputs["Scale"].default_value = tile_scale
checker.inputs["Color1"].default_value = (0.015, 0.015, 0.017, 1.0)  # Classic black
checker.inputs["Color2"].default_value = (0.82, 0.76, 0.63, 1.0)     # Classic cream
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])

# Brick Texture aligned to Checker for subtle grout seams
brick = nodes.new(type="ShaderNodeTexBrick")
brick.location = (-550, -20)
brick.offset = 0.0
brick.offset_frequency = 2
brick.squash = 1.0
brick.squash_frequency = 2
brick.inputs["Scale"].default_value = tile_scale
brick.inputs["Mortar Size"].default_value = 0.018
brick.inputs["Mortar Smooth"].default_value = 0.15
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 1.0
brick.inputs["Row Height"].default_value = 1.0
brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
brick.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Subtle color variation noise
color_noise = nodes.new(type="ShaderNodeTexNoise")
color_noise.location = (-550, -300)
color_noise.inputs["Scale"].default_value = 10.0
color_noise.inputs["Detail"].default_value = 5.0
color_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], color_noise.inputs["Vector"])

mix_color = nodes.new(type="ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.blend_type = "MULTIPLY"
mix_color.location = (-250, 200)
mix_color.inputs["Factor"].default_value = 0.08
links.new(checker.outputs["Color"], mix_color.inputs["A"])
links.new(color_noise.outputs["Color"], mix_color.inputs["B"])

# Mix in subtle dark grey grout color using Brick Fac (1.0 = mortar)
mix_grout = nodes.new(type="ShaderNodeMix")
mix_grout.data_type = "RGBA"
mix_grout.blend_type = "MIX"
mix_grout.location = (0, 200)
mix_grout.inputs["B"].default_value = (0.09, 0.085, 0.08, 1.0)
links.new(brick.outputs["Fac"], mix_grout.inputs["Factor"])
links.new(mix_color.outputs["Result"], mix_grout.inputs["A"])
links.new(mix_grout.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness variation (0.25 - 0.45 for subtle specular sheen, rougher in grout)
rough_noise = nodes.new(type="ShaderNodeTexNoise")
rough_noise.location = (-550, -520)
rough_noise.inputs["Scale"].default_value = 14.0
rough_noise.inputs["Detail"].default_value = 6.0
rough_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], rough_noise.inputs["Vector"])

rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-250, -450)
rough_map.clamp = True
rough_map.inputs["From Min"].default_value = 0.25
rough_map.inputs["From Max"].default_value = 0.75
rough_map.inputs["To Min"].default_value = 0.25
rough_map.inputs["To Max"].default_value = 0.45
links.new(rough_noise.outputs["Fac"], rough_map.inputs["Value"])

mix_rough_grout = nodes.new(type="ShaderNodeMix")
mix_rough_grout.data_type = "FLOAT"
mix_rough_grout.location = (50, -250)
mix_rough_grout.inputs["B"].default_value = 0.78
links.new(brick.outputs["Fac"], mix_rough_grout.inputs["Factor"])
links.new(rough_map.outputs["Result"], mix_rough_grout.inputs["A"])
links.new(mix_rough_grout.outputs["Result"], bsdf.inputs["Roughness"])

# Fine vinyl micro-texture bump + recessed grout seams
bump_noise = nodes.new(type="ShaderNodeTexNoise")
bump_noise.location = (-550, -750)
bump_noise.inputs["Scale"].default_value = 90.0
bump_noise.inputs["Detail"].default_value = 8.0
bump_noise.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], bump_noise.inputs["Vector"])

# Combine micro-bump (inverted/scaled) with grout recess
grout_invert = nodes.new(type="ShaderNodeMath")
grout_invert.operation = "MULTIPLY"
grout_invert.location = (-250, -680)
grout_invert.inputs[1].default_value = -0.6
links.new(brick.outputs["Fac"], grout_invert.inputs[0])

micro_scale = nodes.new(type="ShaderNodeMath")
micro_scale.operation = "MULTIPLY"
micro_scale.location = (-250, -820)
micro_scale.inputs[1].default_value = 0.15
links.new(bump_noise.outputs["Fac"], micro_scale.inputs[0])

bump_add = nodes.new(type="ShaderNodeMath")
bump_add.operation = "ADD"
bump_add.location = (0, -720)
links.new(grout_invert.outputs["Value"], bump_add.inputs[0])
links.new(micro_scale.outputs["Value"], bump_add.inputs[1])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (200, -600)
bump.inputs["Strength"].default_value = 0.12
bump.inputs["Distance"].default_value = 0.003
links.new(bump_add.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
