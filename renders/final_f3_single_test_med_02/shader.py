import bpy

# Create or replace material
mat_name = "Weathered_Cinder_Block_Masonry"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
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
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# 1. Coordinates & Subtle Weathering Distortion
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1100, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-900, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Subtle noise to distort brick lines slightly for weathered irregularity
warp_noise = nodes.new("ShaderNodeTexNoise")
warp_noise.location = (-700, -180)
warp_noise.inputs["Scale"].default_value = 4.0
warp_noise.inputs["Detail"].default_value = 3.0
warp_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

warp_mix = nodes.new("ShaderNodeMix")
warp_mix.data_type = "VECTOR"
warp_mix.location = (-500, 0)
warp_mix.inputs["Factor"].default_value = 0.015
links.new(mapping.outputs["Vector"], warp_mix.inputs["A"])
links.new(warp_noise.outputs["Color"], warp_mix.inputs["B"])

# 2. Brick Texture for Cinder Blocks & Dark Mortar
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-280, 120)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs["Scale"].default_value = 2.5
brick.inputs["Mortar Size"].default_value = 0.025
brick.inputs["Mortar Smooth"].default_value = 0.15
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.5
brick.inputs["Row Height"].default_value = 0.25

# Gray cinder-block tones and dark mortar
brick.inputs["Color1"].default_value = (0.28, 0.28, 0.27, 1.0)
brick.inputs["Color2"].default_value = (0.20, 0.20, 0.19, 1.0)
brick.inputs["Mortar"].default_value = (0.04, 0.04, 0.04, 1.0)
links.new(warp_mix.outputs["Result"], brick.inputs["Vector"])

# 3. Porous Concrete Variation (Noise + Voronoi)
concrete_noise = nodes.new("ShaderNodeTexNoise")
concrete_noise.location = (-500, -400)
concrete_noise.inputs["Scale"].default_value = 18.0
concrete_noise.inputs["Detail"].default_value = 10.0
concrete_noise.inputs["Roughness"].default_value = 0.75
links.new(mapping.outputs["Vector"], concrete_noise.inputs["Vector"])

pore_voronoi = nodes.new("ShaderNodeTexVoronoi")
pore_voronoi.location = (-500, -640)
pore_voronoi.inputs["Scale"].default_value = 45.0
links.new(mapping.outputs["Vector"], pore_voronoi.inputs["Vector"])

# Combine noise and voronoi for concrete grain
grain_mix = nodes.new("ShaderNodeMix")
grain_mix.data_type = "FLOAT"
grain_mix.location = (-250, -480)
grain_mix.inputs["Factor"].default_value = 0.35
links.new(concrete_noise.outputs["Fac"], grain_mix.inputs["A"])
links.new(pore_voronoi.outputs["Distance"], grain_mix.inputs["B"])

# Modulate brick color with concrete grain
color_grain_mix = nodes.new("ShaderNodeMix")
color_grain_mix.data_type = "RGBA"
color_grain_mix.blend_type = "MULTIPLY"
color_grain_mix.location = (0, 120)
color_grain_mix.inputs["Factor"].default_value = 0.35
links.new(brick.outputs["Color"], color_grain_mix.inputs["A"])
links.new(grain_mix.outputs["Result"], color_grain_mix.inputs["B"])

# 4. Ambient Occlusion for Crevice & Weathering Darkening
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (0, 320)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.35
links.new(color_grain_mix.outputs["Result"], ao.inputs["Color"])

ao_mix = nodes.new("ShaderNodeMix")
ao_mix.data_type = "RGBA"
ao_mix.blend_type = "MULTIPLY"
ao_mix.location = (240, 160)
ao_mix.inputs["Factor"].default_value = 0.65
links.new(color_grain_mix.outputs["Result"], ao_mix.inputs["A"])
links.new(ao.outputs["AO"], ao_mix.inputs["B"])
links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])

# 5. Roughness (0.75 - 0.95)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (240, -120)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.75
rough_map.inputs["To Max"].default_value = 0.95
links.new(grain_mix.outputs["Result"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# 6. Multi-scale Bump (Mortar depth + Rough stone/concrete grain)
# Brick Fac is 1.0 on mortar, 0.0 on brick; invert or subtract so mortar is recessed
mortar_bump = nodes.new("ShaderNodeBump")
mortar_bump.location = (180, -400)
mortar_bump.invert = True
mortar_bump.inputs["Strength"].default_value = 0.65
mortar_bump.inputs["Distance"].default_value = 0.02
links.new(brick.outputs["Fac"], mortar_bump.inputs["Height"])

stone_bump = nodes.new("ShaderNodeBump")
stone_bump.location = (380, -400)
stone_bump.inputs["Strength"].default_value = 0.45
stone_bump.inputs["Distance"].default_value = 0.008
links.new(grain_mix.outputs["Result"], stone_bump.inputs["Height"])
links.new(mortar_bump.outputs["Normal"], stone_bump.inputs["Normal"])
links.new(stone_bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
