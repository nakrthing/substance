import bpy

# Ensure material exists or create new
mat_name = "WetTerracottaRoofTiles"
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
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Roughness"].default_value = 0.03
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# Mapping for tile rows
tile_map = nodes.new("ShaderNodeMapping")
tile_map.location = (-800, 200)
tile_map.inputs["Scale"].default_value = (2.5, 2.5, 2.5)
links.new(tex_coord.outputs["Object"], tile_map.inputs["Vector"])

# Subtle wave distortion for curved Mediterranean tile rows
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-600, 350)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 2.0
wave.inputs["Distortion"].default_value = 1.5
wave.inputs["Detail"].default_value = 2.0
links.new(tile_map.outputs["Vector"], wave.inputs["Vector"])

vec_add = nodes.new("ShaderNodeVectorMath")
vec_add.location = (-400, 250)
vec_add.operation = "ADD"
links.new(tile_map.outputs["Vector"], vec_add.inputs[0])

vec_scale = nodes.new("ShaderNodeVectorMath")
vec_scale.location = (-400, 420)
vec_scale.operation = "SCALE"
vec_scale.inputs["Scale"].default_value = 0.08
links.new(wave.outputs["Color"], vec_scale.inputs[0])
links.new(vec_scale.outputs["Vector"], vec_add.inputs[1])

# Brick Texture for terracotta tile rows
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-200, 250)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs["Scale"].default_value = 3.5
brick.inputs["Mortar Size"].default_value = 0.025
brick.inputs["Mortar Smooth"].default_value = 0.25
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.45
brick.inputs["Row Height"].default_value = 0.55
brick.inputs["Color1"].default_value = (0.56, 0.17, 0.07, 1.0)  # Warm terracotta
brick.inputs["Color2"].default_value = (0.38, 0.11, 0.04, 1.0)  # Deeper burnt clay
brick.inputs["Mortar"].default_value = (0.05, 0.035, 0.025, 1.0) # Dark damp overlap
links.new(vec_add.outputs["Vector"], brick.inputs["Vector"])

# Weathered clay mottling noise
clay_noise = nodes.new("ShaderNodeTexNoise")
clay_noise.location = (-200, -50)
clay_noise.inputs["Scale"].default_value = 12.0
clay_noise.inputs["Detail"].default_value = 8.0
clay_noise.inputs["Roughness"].default_value = 0.65
links.new(tile_map.outputs["Vector"], clay_noise.inputs["Vector"])

clay_ramp = nodes.new("ShaderNodeValToRGB")
clay_ramp.location = (20, -50)
clay_ramp.color_ramp.elements[0].position = 0.3
clay_ramp.color_ramp.elements[0].color = (0.32, 0.10, 0.04, 1.0)
clay_ramp.color_ramp.elements[1].position = 0.75
clay_ramp.color_ramp.elements[1].color = (0.65, 0.24, 0.10, 1.0)
links.new(clay_noise.outputs["Fac"], clay_ramp.inputs["Fac"])

mix_clay = nodes.new("ShaderNodeMix")
mix_clay.data_type = "RGBA"
mix_clay.blend_type = "OVERLAY"
mix_clay.location = (250, 200)
mix_clay.inputs["Factor"].default_value = 0.45
links.new(brick.outputs["Color"], mix_clay.inputs[6])
links.new(clay_ramp.outputs["Color"], mix_clay.inputs[7])

# Ambient Occlusion for dark damp grime under overlaps
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (20, 450)
ao.samples = 8
ao.inputs["Distance"].default_value = 0.25
links.new(mix_clay.outputs[2], ao.inputs["Color"])

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (220, 450)
ao_ramp.color_ramp.elements[0].position = 0.15
ao_ramp.color_ramp.elements[0].color = (0.05, 0.03, 0.02, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.7
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

mix_ao = nodes.new("ShaderNodeMix")
mix_ao.data_type = "RGBA"
mix_ao.blend_type = "MULTIPLY"
mix_ao.location = (420, 250)
mix_ao.inputs["Factor"].default_value = 0.85
links.new(mix_clay.outputs[2], mix_ao.inputs[6])
links.new(ao_ramp.outputs["Color"], mix_ao.inputs[7])
links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

# Glossy wet raindrop streaks via stretched Noise Texture
streak_map = nodes.new("ShaderNodeMapping")
streak_map.location = (-800, -300)
streak_map.inputs["Scale"].default_value = (10.0, 10.0, 1.2)
links.new(tex_coord.outputs["Object"], streak_map.inputs["Vector"])

streak_noise = nodes.new("ShaderNodeTexNoise")
streak_noise.location = (-550, -300)
streak_noise.inputs["Scale"].default_value = 3.5
streak_noise.inputs["Detail"].default_value = 8.0
streak_noise.inputs["Roughness"].default_value = 0.55
links.new(streak_map.outputs["Vector"], streak_noise.inputs["Vector"])

streak_ramp = nodes.new("ShaderNodeValToRGB")
streak_ramp.location = (-300, -300)
streak_ramp.color_ramp.elements[0].position = 0.42
streak_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
streak_ramp.color_ramp.elements[1].position = 0.62
streak_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(streak_noise.outputs["Fac"], streak_ramp.inputs["Fac"])

# Roughness: wet streaks = 0.06, damp clay = 0.45
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (250, -180)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.45
rough_map.inputs["To Max"].default_value = 0.06
links.new(streak_ramp.outputs["Color"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Coat Weight: wet streaks = 1.0, damp clay = 0.15
coat_map = nodes.new("ShaderNodeMapRange")
coat_map.location = (250, -350)
coat_map.inputs["From Min"].default_value = 0.0
coat_map.inputs["From Max"].default_value = 1.0
coat_map.inputs["To Min"].default_value = 0.15
coat_map.inputs["To Max"].default_value = 1.0
links.new(streak_ramp.outputs["Color"], coat_map.inputs["Value"])
links.new(coat_map.outputs["Result"], bsdf.inputs["Coat Weight"])

# Weathered clay Bump (brick mortar + fine clay noise)
bump_mix = nodes.new("ShaderNodeMath")
bump_mix.location = (20, -520)
bump_mix.operation = "MULTIPLY_ADD"
bump_mix.inputs[1].default_value = 0.35
links.new(clay_noise.outputs["Fac"], bump_mix.inputs[0])
links.new(brick.outputs["Fac"], bump_mix.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (350, -520)
bump.inputs["Strength"].default_value = 0.35
bump.inputs["Distance"].default_value = 0.02
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
