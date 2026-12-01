import bpy

# Create or get material
mat_name = "NeroMarquinaMarble"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.55
bsdf.inputs["Coat Weight"].default_value = 0.25
bsdf.inputs["Coat Roughness"].default_value = 0.03
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise for distorting the Wave Texture
noise_distort = nodes.new("ShaderNodeTexNoise")
noise_distort.location = (-550, -220)
noise_distort.inputs["Scale"].default_value = 3.2
noise_distort.inputs["Detail"].default_value = 8.0
noise_distort.inputs["Roughness"].default_value = 0.62
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

# Mix original vector with noise color to distort coordinates
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-320, 0)
mix_vec.inputs["Factor"].default_value = 0.28
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_distort.outputs["Color"], mix_vec.inputs["B"])

# Wave Texture for lightning veins
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-100, 0)
wave.wave_type = "BANDS"
wave.bands_direction = "DIAGONAL"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 2.2
wave.inputs["Distortion"].default_value = 7.5
wave.inputs["Detail"].default_value = 6.0
wave.inputs["Detail Scale"].default_value = 2.0
wave.inputs["Detail Roughness"].default_value = 0.55
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Tight Color Ramp for crisp golden-white veins on deep black base
ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (160, 120)
cr = ramp.color_ramp
cr.interpolation = "LINEAR"

# Set endpoints first before inserting new stops
e_start = cr.elements[0]
e_start.position = 0.0
e_start.color = (0.012, 0.012, 0.015, 1.0)

e_end = cr.elements[1]
e_end.position = 0.98
e_end.color = (0.96, 0.91, 0.80, 1.0)

# Keep surface predominantly deep black up to 0.88
e_black_end = cr.elements.new(0.88)
e_black_end.color = (0.012, 0.012, 0.015, 1.0)

# Thin golden edge before the crisp white-gold core
e_gold = cr.elements.new(0.93)
e_gold.color = (0.68, 0.46, 0.16, 1.0)

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle micro-roughness variation for polished marble
noise_rough = nodes.new("ShaderNodeTexNoise")
noise_rough.location = (-100, -260)
noise_rough.inputs["Scale"].default_value = 18.0
noise_rough.inputs["Detail"].default_value = 4.0
noise_rough.inputs["Roughness"].default_value = 0.5
links.new(mapping.outputs["Vector"], noise_rough.inputs["Vector"])

map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (160, -140)
map_rough.inputs["From Min"].default_value = 0.25
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.04
map_rough.inputs["To Max"].default_value = 0.10
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Light Bump along the veins
bump = nodes.new("ShaderNodeBump")
bump.location = (220, -340)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.005
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
