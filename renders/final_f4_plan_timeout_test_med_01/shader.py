import bpy

# Ensure material exists or create a new one
mat_name = "VinylCheckerboard"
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
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.5
bsdf.inputs["Coat Weight"].default_value = 0.25
bsdf.inputs["Coat Roughness"].default_value = 0.15
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-600, 0)
mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Checkerboard Pattern (Black & Cream)
checker = nodes.new("ShaderNodeTexChecker")
checker.location = (-300, 250)
checker.inputs["Scale"].default_value = 4.0
checker.inputs["Color1"].default_value = (0.025, 0.025, 0.028, 1.0)  # Classic black vinyl
checker.inputs["Color2"].default_value = (0.78, 0.72, 0.58, 1.0)    # Classic cream vinyl
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])

# Tile Seam Mask using Brick Texture
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-300, -50)
brick.offset = 0.0
brick.inputs["Scale"].default_value = 4.0
brick.inputs["Mortar Size"].default_value = 0.015
brick.inputs["Mortar Smooth"].default_value = 0.2
brick.inputs["Brick Width"].default_value = 1.0
brick.inputs["Row Height"].default_value = 1.0
brick.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
brick.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
brick.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1.0)
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Subtle surface wear / variation noise
noise_var = nodes.new("ShaderNodeTexNoise")
noise_var.location = (-300, -350)
noise_var.inputs["Scale"].default_value = 15.0
noise_var.inputs["Detail"].default_value = 6.0
noise_var.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_var.inputs["Vector"])

# Mix subtle noise into base color
mix_wear = nodes.new("ShaderNodeMix")
mix_wear.data_type = "RGBA"
mix_wear.blend_type = "MULTIPLY"
mix_wear.location = (0, 250)
mix_wear.inputs["Factor"].default_value = 0.08
links.new(checker.outputs["Color"], mix_wear.inputs["A"])
links.new(noise_var.outputs["Color"], mix_wear.inputs["B"])

# Mix grout/seam color into base color
mix_seam = nodes.new("ShaderNodeMix")
mix_seam.data_type = "RGBA"
mix_seam.location = (250, 250)
mix_seam.inputs["B"].default_value = (0.08, 0.075, 0.07, 1.0)
links.new(brick.outputs["Fac"], mix_seam.inputs["Factor"])
links.new(mix_wear.outputs["Result"], mix_seam.inputs["A"])
links.new(mix_seam.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness variation
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (250, -50)
map_rough.inputs["From Min"].default_value = 0.3
map_rough.inputs["From Max"].default_value = 0.7
map_rough.inputs["To Min"].default_value = 0.18
map_rough.inputs["To Max"].default_value = 0.34
links.new(noise_var.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Micro-texture & seam bump
noise_micro = nodes.new("ShaderNodeTexNoise")
noise_micro.location = (-300, -600)
noise_micro.inputs["Scale"].default_value = 60.0
noise_micro.inputs["Detail"].default_value = 8.0
links.new(mapping.outputs["Vector"], noise_micro.inputs["Vector"])

math_bump = nodes.new("ShaderNodeMath")
math_bump.operation = "SUBTRACT"
math_bump.location = (50, -400)
links.new(noise_micro.outputs["Fac"], math_bump.inputs[0])
links.new(brick.outputs["Fac"], math_bump.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -350)
bump.inputs["Strength"].default_value = 0.06
bump.inputs["Distance"].default_value = 0.005
links.new(math_bump.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
