import bpy

# Create or get material
mat_name = "Weathered_CinderBlock_Masonry"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.52
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Brick Texture (cinder-block proportions ~2:1)
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-400, 200)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs["Scale"].default_value = 3.5
brick.inputs["Mortar Size"].default_value = 0.025
brick.inputs["Mortar Smooth"].default_value = 0.12
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.25
brick.inputs["Color1"].default_value = (0.30, 0.31, 0.32, 1.0)
brick.inputs["Color2"].default_value = (0.20, 0.21, 0.22, 1.0)
brick.inputs["Mortar"].default_value = (0.05, 0.05, 0.055, 1.0)
links.new(mapping.outputs["Vector"], brick.inputs["Vector"])

# Fine stone grain noise
noise_fine = nodes.new("ShaderNodeTexNoise")
noise_fine.location = (-400, -150)
noise_fine.inputs["Scale"].default_value = 28.0
noise_fine.inputs["Detail"].default_value = 10.0
noise_fine.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

# Coarse weathering noise
noise_coarse = nodes.new("ShaderNodeTexNoise")
noise_coarse.location = (-400, -400)
noise_coarse.inputs["Scale"].default_value = 4.0
noise_coarse.inputs["Detail"].default_value = 5.0
noise_coarse.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_coarse.inputs["Vector"])

# Mix Brick Color with fine noise for mottled concrete look
mix_fine = nodes.new("ShaderNodeMix")
mix_fine.location = (-50, 200)
mix_fine.data_type = 'RGBA'
mix_fine.blend_type = 'MULTIPLY'
mix_fine.inputs["Factor"].default_value = 0.35
links.new(brick.outputs["Color"], mix_fine.inputs[6])       # A
links.new(noise_fine.outputs["Color"], mix_fine.inputs[7])  # B

# Mix with coarse weathering noise for damp/grime patches
mix_coarse = nodes.new("ShaderNodeMix")
mix_coarse.location = (200, 200)
mix_coarse.data_type = 'RGBA'
mix_coarse.blend_type = 'MULTIPLY'
mix_coarse.inputs["Factor"].default_value = 0.3
links.new(mix_fine.outputs[2], mix_coarse.inputs[6])         # A
links.new(noise_coarse.outputs["Color"], mix_coarse.inputs[7])  # B

links.new(mix_coarse.outputs[2], bsdf.inputs["Base Color"])

# Roughness variation (0.75 - 0.95)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (200, -50)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.75
rough_map.inputs["To Max"].default_value = 0.95
links.new(noise_fine.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Bump: recess mortar (Brick Fac is 1.0 in mortar, 0.0 in brick) + rough stone grain
mortar_depth = nodes.new("ShaderNodeMath")
mortar_depth.location = (-50, -250)
mortar_depth.operation = 'MULTIPLY'
mortar_depth.inputs[1].default_value = -0.8
links.new(brick.outputs["Fac"], mortar_depth.inputs[0])

stone_height = nodes.new("ShaderNodeMath")
stone_height.location = (-50, -400)
stone_height.operation = 'MULTIPLY'
stone_height.inputs[1].default_value = 0.45
links.new(noise_fine.outputs["Fac"], stone_height.inputs[0])

combine_height = nodes.new("ShaderNodeMath")
combine_height.location = (150, -300)
combine_height.operation = 'ADD'
links.new(mortar_depth.outputs["Value"], combine_height.inputs[0])
links.new(stone_height.outputs["Value"], combine_height.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (350, -250)
bump.inputs["Strength"].default_value = 0.6
bump.inputs["Distance"].default_value = 0.02
links.new(combine_height.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
