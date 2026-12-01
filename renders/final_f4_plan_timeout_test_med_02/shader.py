import bpy

# Clear or create material
mat_name = "Weathered_CinderBlock_Masonry"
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
out.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
bsdf.inputs["IOR"].default_value = 1.5
if "Specular IOR Level" in bsdf.inputs:
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Brick Texture (Running-bond cinder blocks)
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-400, 200)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.squash_frequency = 2
brick.inputs["Color1"].default_value = (0.32, 0.33, 0.34, 1.0)
brick.inputs["Color2"].default_value = (0.22, 0.23, 0.24, 1.0)
brick.inputs["Mortar"].default_value = (0.07, 0.07, 0.075, 1.0)
brick.inputs["Scale"].default_value = 3.2
brick.inputs["Mortar Size"].default_value = 0.022
brick.inputs["Mortar Smooth"].default_value = 0.12
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.65
brick.inputs["Row Height"].default_value = 0.32
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Single Noise Texture for weathering & rough stone texture
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-400, -150)
noise.inputs["Scale"].default_value = 12.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# ColorRamp for weathered grime variation
grime_ramp = nodes.new("ShaderNodeValToRGB")
grime_ramp.location = (-150, -50)
grime_ramp.color_ramp.elements[0].position = 0.3
grime_ramp.color_ramp.elements[0].color = (0.55, 0.56, 0.54, 1.0)
grime_ramp.color_ramp.elements[1].position = 0.75
grime_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise.outputs["Fac"], grime_ramp.inputs["Fac"])

# Mix grime into brick color
mix_grime = nodes.new("ShaderNodeMix")
mix_grime.data_type = "RGBA"
mix_grime.blend_type = "MULTIPLY"
mix_grime.location = (180, 180)
mix_grime.inputs["Factor"].default_value = 0.55
links.new(brick.outputs["Color"], mix_grime.inputs[6])
links.new(grime_ramp.outputs["Color"], mix_grime.inputs[7])
links.new(mix_grime.outputs[2], bsdf.inputs["Base Color"])

# Roughness (0.75 - 0.95)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (180, -20)
map_rough.inputs["From Min"].default_value = 0.25
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.75
map_rough.inputs["To Max"].default_value = 0.95
links.new(noise.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Bump: combine rough stone noise + Brick mortar
bump_stone = nodes.new("ShaderNodeBump")
bump_stone.location = (100, -260)
bump_stone.inputs["Strength"].default_value = 0.35
bump_stone.inputs["Distance"].default_value = 0.015
links.new(noise.outputs["Fac"], bump_stone.inputs["Height"])

bump_mortar = nodes.new("ShaderNodeBump")
bump_mortar.location = (300, -260)
bump_mortar.invert = True
bump_mortar.inputs["Strength"].default_value = 0.65
bump_mortar.inputs["Distance"].default_value = 0.025
links.new(brick.outputs["Fac"], bump_mortar.inputs["Height"])
links.new(bump_stone.outputs["Normal"], bump_mortar.inputs["Normal"])
links.new(bump_mortar.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
