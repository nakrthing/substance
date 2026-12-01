import bpy

# Ensure material exists or create a new one
mat = bpy.data.materials.new(name="Checkerboard_Vinyl_Tiles")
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

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Checkerboard Pattern (Classic Black & Cream)
checker = nodes.new(type="ShaderNodeTexChecker")
checker.location = (-300, 200)
checker.inputs["Scale"].default_value = 4.0
checker.inputs["Color1"].default_value = (0.76, 0.69, 0.54, 1.0)  # Warm cream
checker.inputs["Color2"].default_value = (0.025, 0.025, 0.028, 1.0)  # Classic vinyl black
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])

# Brick Texture for aligned tile seams / grout mask
brick = nodes.new(type="ShaderNodeTexBrick")
brick.location = (-300, -100)
brick.offset = 0.0
brick.squash = 1.0
brick.inputs["Scale"].default_value = 4.0
brick.inputs["Mortar Size"].default_value = 0.015
brick.inputs["Mortar Smooth"].default_value = 0.25
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 1.0
brick.inputs["Row Height"].default_value = 1.0
brick.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
brick.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
brick.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1.0)
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Subtle vinyl micro-texture noise
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-300, -450)
noise.inputs["Scale"].default_value = 45.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Mix Base Color with Mortar Color
mix_color = nodes.new(type="ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (200, 200)
mix_color.inputs["B"].default_value = (0.08, 0.075, 0.07, 1.0)  # Dark grout
links.new(brick.outputs["Color"], mix_color.inputs["Factor"])
links.new(checker.outputs["Color"], mix_color.inputs["A"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness: subtle vinyl sheen (0.22 - 0.34) + matte grout (0.75)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (0, -250)
rough_map.inputs["From Min"].default_value = 0.3
rough_map.inputs["From Max"].default_value = 0.7
rough_map.inputs["To Min"].default_value = 0.22
rough_map.inputs["To Max"].default_value = 0.34
links.new(noise.outputs["Fac"], rough_map.inputs["Value"])

mix_rough = nodes.new(type="ShaderNodeMix")
mix_rough.data_type = "FLOAT"
mix_rough.location = (250, -150)
mix_rough.inputs["B"].default_value = 0.75
links.new(brick.outputs["Color"], mix_rough.inputs["Factor"])
links.new(rough_map.outputs["Result"], mix_rough.inputs["A"])
links.new(mix_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Bump: recessed seams + faint vinyl micro-texture
math_sub = nodes.new(type="ShaderNodeMath")
math_sub.operation = "SUBTRACT"
math_sub.location = (0, -480)
math_sub.inputs[0].default_value = 1.0
links.new(brick.outputs["Color"], math_sub.inputs[1])

math_add = nodes.new(type="ShaderNodeMath")
math_add.operation = "MULTIPLY_ADD"
math_add.location = (180, -480)
math_add.inputs[1].default_value = 0.08
links.new(noise.outputs["Fac"], math_add.inputs[0])
links.new(math_sub.outputs["Value"], math_add.inputs[2])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (380, -350)
bump.inputs["Strength"].default_value = 0.15
bump.inputs["Distance"].default_value = 0.005
links.new(math_add.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
