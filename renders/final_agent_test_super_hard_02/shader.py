import bpy

# Clear or create material
mat_name = "WetTerracottaRoofTiles"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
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
bsdf.location = (550, 0)
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Roughness"].default_value = 0.03
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1100, 0)

# Subtle distortion for organic curved tile rows
distort_noise = nodes.new("ShaderNodeTexNoise")
distort_noise.location = (-850, 220)
distort_noise.inputs["Scale"].default_value = 3.2
distort_noise.inputs["Detail"].default_value = 3.0
distort_noise.inputs["Roughness"].default_value = 0.5
links.new(tex_coord.outputs["Generated"], distort_noise.inputs["Vector"])

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-650, 150)
mix_vec.inputs["Factor"].default_value = 0.055
links.new(tex_coord.outputs["Generated"], mix_vec.inputs["A"])
links.new(distort_noise.outputs["Color"], mix_vec.inputs["B"])

# Brick Texture for Mediterranean tile rows
brick = nodes.new("ShaderNodeTexBrick")
brick.location = (-400, 200)
brick.offset = 0.5
brick.offset_frequency = 2
brick.squash = 1.0
brick.inputs["Scale"].default_value = 5.0
brick.inputs["Mortar Size"].default_value = 0.04
brick.inputs["Mortar Smooth"].default_value = 0.55
brick.inputs["Bias"].default_value = 0.0
brick.inputs["Brick Width"].default_value = 0.44
brick.inputs["Row Height"].default_value = 0.28
brick.inputs["Color1"].default_value = (0.15, 0.15, 0.15, 1.0)
brick.inputs["Color2"].default_value = (0.85, 0.85, 0.85, 1.0)
brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
links.new(mix_vec.outputs["Result"], brick.inputs["Vector"])

# Bright warm orange-red terracotta clay color variation
clay_ramp = nodes.new("ShaderNodeValToRGB")
clay_ramp.location = (-120, 320)
cr = clay_ramp.color_ramp
cr.elements[0].position = 0.05
cr.elements[0].color = (0.45, 0.14, 0.045, 1.0)  # Deep warm terracotta
cr.elements[1].position = 0.95
cr.elements[1].color = (0.90, 0.36, 0.12, 1.0)   # Bright orange-red clay
e_mid = cr.elements.new(0.5)
e_mid.color = (0.72, 0.26, 0.08, 1.0)            # Mid terracotta
links.new(brick.outputs["Color"], clay_ramp.inputs["Fac"])

# Weathered clay fine noise
clay_noise = nodes.new("ShaderNodeTexNoise")
clay_noise.location = (-400, -120)
clay_noise.inputs["Scale"].default_value = 24.0
clay_noise.inputs["Detail"].default_value = 8.0
clay_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], clay_noise.inputs["Vector"])

# Subtle weathered noise into clay color without over-darkening
mix_weather = nodes.new("ShaderNodeMix")
mix_weather.data_type = "RGBA"
mix_weather.blend_type = "MULTIPLY"
mix_weather.location = (120, 260)
mix_weather.inputs["Factor"].default_value = 0.16
links.new(clay_ramp.outputs["Color"], mix_weather.inputs["A"])
links.new(clay_noise.outputs["Color"], mix_weather.inputs["B"])

# Ambient Occlusion for dark damp grime under overlaps
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-120, 520)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (80, 520)
ao_ramp.color_ramp.elements[0].position = 0.22
ao_ramp.color_ramp.elements[0].color = (0.25, 0.16, 0.12, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.78
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

mix_ao = nodes.new("ShaderNodeMix")
mix_ao.data_type = "RGBA"
mix_ao.blend_type = "MULTIPLY"
mix_ao.location = (300, 320)
mix_ao.inputs["Factor"].default_value = 0.65
links.new(mix_weather.outputs["Result"], mix_ao.inputs["A"])
links.new(ao_ramp.outputs["Color"], mix_ao.inputs["B"])

# Stretched Noise Texture for distinct glossy wet raindrop streaks
streak_map = nodes.new("ShaderNodeMapping")
streak_map.location = (-850, -350)
streak_map.inputs["Scale"].default_value = (18.0, 18.0, 1.2)
links.new(tex_coord.outputs["Object"], streak_map.inputs["Vector"])

streak_noise = nodes.new("ShaderNodeTexNoise")
streak_noise.location = (-620, -350)
streak_noise.inputs["Scale"].default_value = 1.8
streak_noise.inputs["Detail"].default_value = 4.0
streak_noise.inputs["Roughness"].default_value = 0.55
links.new(streak_map.outputs["Vector"], streak_noise.inputs["Vector"])

streak_ramp = nodes.new("ShaderNodeValToRGB")
streak_ramp.location = (-360, -350)
streak_ramp.color_ramp.elements[0].position = 0.46
streak_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
streak_ramp.color_ramp.elements[1].position = 0.56
streak_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(streak_noise.outputs["Fac"], streak_ramp.inputs["Fac"])

# Darken base color slightly in wet streaks
wet_darken = nodes.new("ShaderNodeMix")
wet_darken.data_type = "RGBA"
wet_darken.blend_type = "MULTIPLY"
wet_darken.location = (380, 180)
wet_darken.inputs["B"].default_value = (0.78, 0.72, 0.68, 1.0)
links.new(streak_ramp.outputs["Color"], wet_darken.inputs["Factor"])
links.new(mix_ao.outputs["Result"], wet_darken.inputs["A"])
links.new(wet_darken.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness: very low in wet streaks (0.03), higher on damp clay (0.48)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (220, -150)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.48
rough_map.inputs["To Max"].default_value = 0.03
links.new(streak_ramp.outputs["Color"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Coat Weight for wet sheen
coat_map = nodes.new("ShaderNodeMapRange")
coat_map.location = (220, -350)
coat_map.inputs["From Min"].default_value = 0.0
coat_map.inputs["From Max"].default_value = 1.0
coat_map.inputs["To Min"].default_value = 0.15
coat_map.inputs["To Max"].default_value = 1.0
links.new(streak_ramp.outputs["Color"], coat_map.inputs["Value"])
links.new(coat_map.outputs["Result"], bsdf.inputs["Coat Weight"])

# Weathered clay + Brick tile edge Bump
bump_mix = nodes.new("ShaderNodeMath")
bump_mix.operation = "ADD"
bump_mix.location = (-80, -520)
links.new(brick.outputs["Fac"], bump_mix.inputs[0])

bump_scale = nodes.new("ShaderNodeMath")
bump_scale.operation = "MULTIPLY"
bump_scale.location = (-240, -520)
bump_scale.inputs[1].default_value = 0.25
links.new(clay_noise.outputs["Fac"], bump_scale.inputs[0])
links.new(bump_scale.outputs["Value"], bump_mix.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (280, -520)
bump.inputs["Strength"].default_value = 0.75
bump.inputs["Distance"].default_value = 0.035
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
