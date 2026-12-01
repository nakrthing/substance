import bpy

# Ensure we have a clean material
mat_name = "SnowDustedCobblestone"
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
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1200, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-1000, 0)
mapping.inputs["Scale"].default_value = (2.8, 2.8, 2.8)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Cobblestone Voronoi (Distance to Edge for mortar & rounded domes)
vor_edge = nodes.new("ShaderNodeTexVoronoi")
vor_edge.location = (-750, 200)
vor_edge.feature = "DISTANCE_TO_EDGE"
vor_edge.inputs["Scale"].default_value = 3.5
vor_edge.inputs["Randomness"].default_value = 0.85
links.new(mapping.outputs["Vector"], vor_edge.inputs["Vector"])

# Cobblestone Voronoi (F1 for per-stone natural value/tone variation)
vor_f1 = nodes.new("ShaderNodeTexVoronoi")
vor_f1.location = (-750, -50)
vor_f1.feature = "F1"
vor_f1.inputs["Scale"].default_value = 3.5
vor_f1.inputs["Randomness"].default_value = 0.85
links.new(mapping.outputs["Vector"], vor_f1.inputs["Vector"])

# Convert Voronoi F1 Color to grayscale, then map to natural granite stone tones
vor_bw = nodes.new("ShaderNodeRGBToBW")
vor_bw.location = (-550, -50)
links.new(vor_f1.outputs["Color"], vor_bw.inputs["Color"])

ramp_stone_tint = nodes.new("ShaderNodeValToRGB")
ramp_stone_tint.location = (-380, -50)
ramp_stone_tint.color_ramp.elements[0].position = 0.15
ramp_stone_tint.color_ramp.elements[0].color = (0.10, 0.10, 0.11, 1.0)  # Cool dark slate
e_st_mid = ramp_stone_tint.color_ramp.elements.new(0.5)
e_st_mid.color = (0.20, 0.19, 0.18, 1.0)  # Neutral granite grey
ramp_stone_tint.color_ramp.elements[2].position = 0.85
ramp_stone_tint.color_ramp.elements[2].color = (0.28, 0.25, 0.23, 1.0)  # Warm granite taupe
links.new(vor_bw.outputs["Val"], ramp_stone_tint.inputs["Fac"])

# Rounded Paver Height Ramp
ramp_paver = nodes.new("ShaderNodeValToRGB")
ramp_paver.location = (-500, 250)
ramp_paver.color_ramp.interpolation = "EASE"
ramp_paver.color_ramp.elements[0].position = 0.02
ramp_paver.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_paver.color_ramp.elements[1].position = 0.16
ramp_paver.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(vor_edge.outputs["Distance"], ramp_paver.inputs["Fac"])

# 2. Multi-tone Granite Noise
noise_granite = nodes.new("ShaderNodeTexNoise")
noise_granite.location = (-750, -300)
noise_granite.inputs["Scale"].default_value = 26.0
noise_granite.inputs["Detail"].default_value = 10.0
noise_granite.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_granite.inputs["Vector"])

ramp_granite = nodes.new("ShaderNodeValToRGB")
ramp_granite.location = (-500, -300)
ramp_granite.color_ramp.elements[0].position = 0.25
ramp_granite.color_ramp.elements[0].color = (0.05, 0.05, 0.055, 1.0)
e_mid = ramp_granite.color_ramp.elements.new(0.55)
e_mid.color = (0.16, 0.155, 0.15, 1.0)
ramp_granite.color_ramp.elements[2].position = 0.82
ramp_granite.color_ramp.elements[2].color = (0.28, 0.27, 0.26, 1.0)
links.new(noise_granite.outputs["Fac"], ramp_granite.inputs["Fac"])

# Mix per-stone natural tint into granite
mix_stone_tint = nodes.new("ShaderNodeMix")
mix_stone_tint.location = (-200, -250)
mix_stone_tint.data_type = "RGBA"
mix_stone_tint.blend_type = "MULTIPLY"
mix_stone_tint.inputs["Factor"].default_value = 0.65
links.new(ramp_granite.outputs["Color"], mix_stone_tint.inputs[6])
links.new(ramp_stone_tint.outputs["Color"], mix_stone_tint.inputs[7])

# Darken mortar crevices
mix_mortar = nodes.new("ShaderNodeMix")
mix_mortar.location = (-20, -200)
mix_mortar.data_type = "RGBA"
mix_mortar.inputs[6].default_value = (0.02, 0.02, 0.025, 1.0)  # Dark wet mortar
links.new(ramp_paver.outputs["Color"], mix_mortar.inputs["Factor"])
links.new(mix_stone_tint.outputs[2], mix_mortar.inputs[7])

# 3. Snow Mask: Ambient Occlusion + Mortar Crevices + Upper Pockets + Noise
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-750, 550)
ao.samples = 16
ao.only_local = True
ao.inputs["Distance"].default_value = 0.25

# Invert AO (1.0 in crevices)
inv_ao = nodes.new("ShaderNodeMath")
inv_ao.location = (-550, 550)
inv_ao.operation = "SUBTRACT"
inv_ao.inputs[0].default_value = 1.0
links.new(ao.outputs["AO"], inv_ao.inputs[1])

# Upper pockets via Normal Z
geom = nodes.new("ShaderNodeNewGeometry")
geom.location = (-750, 750)
sep_norm = nodes.new("ShaderNodeSeparateXYZ")
sep_norm.location = (-550, 750)
links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])

# Noise to break up snow
noise_snow = nodes.new("ShaderNodeTexNoise")
noise_snow.location = (-550, 400)
noise_snow.inputs["Scale"].default_value = 7.0
noise_snow.inputs["Detail"].default_value = 6.0
noise_snow.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_snow.inputs["Vector"])

# Combine AO crevices + inverted paver height (mortar)
inv_paver = nodes.new("ShaderNodeMath")
inv_paver.location = (-350, 350)
inv_paver.operation = "SUBTRACT"
inv_paver.inputs[0].default_value = 1.0
links.new(ramp_paver.outputs["Color"], inv_paver.inputs[1])

add_crevice = nodes.new("ShaderNodeMath")
add_crevice.location = (-200, 500)
add_crevice.operation = "MAXIMUM"
links.new(inv_ao.outputs["Value"], add_crevice.inputs[0])
links.new(inv_paver.outputs["Value"], add_crevice.inputs[1])

# Multiply by Z-normal bias (upper pockets)
math_up = nodes.new("ShaderNodeMath")
math_up.location = (-350, 700)
math_up.operation = "MULTIPLY_ADD"
math_up.inputs[1].default_value = 0.45
math_up.inputs[2].default_value = 0.55
links.new(sep_norm.outputs["Z"], math_up.inputs[0])

mul_snow_area = nodes.new("ShaderNodeMath")
mul_snow_area.location = (-50, 550)
mul_snow_area.operation = "MULTIPLY"
links.new(add_crevice.outputs["Value"], mul_snow_area.inputs[0])
links.new(math_up.outputs["Value"], mul_snow_area.inputs[1])

# Add snow noise variation
mix_snow_noise = nodes.new("ShaderNodeMath")
mix_snow_noise.location = (100, 500)
mix_snow_noise.operation = "MULTIPLY"
links.new(mul_snow_area.outputs["Value"], mix_snow_noise.inputs[0])
links.new(noise_snow.outputs["Fac"], mix_snow_noise.inputs[1])

# Crisp powdery snow mask ramp
ramp_snow = nodes.new("ShaderNodeValToRGB")
ramp_snow.location = (250, 500)
ramp_snow.color_ramp.elements[0].position = 0.18
ramp_snow.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_snow.color_ramp.elements[1].position = 0.36
ramp_snow.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(mix_snow_noise.outputs["Value"], ramp_snow.inputs["Fac"])

# 4. Base Color: Mix Wet Granite Stone & Crisp White Snow
mix_final_col = nodes.new("ShaderNodeMix")
mix_final_col.location = (420, 150)
mix_final_col.data_type = "RGBA"
mix_final_col.inputs[7].default_value = (0.93, 0.96, 1.0, 1.0)  # Crisp white powdery snow
links.new(ramp_snow.outputs["Color"], mix_final_col.inputs["Factor"])
links.new(mix_mortar.outputs[2], mix_final_col.inputs[6])
links.new(mix_final_col.outputs[2], bsdf.inputs["Base Color"])

# 5. Roughness & Icy Wet Coat: Icy Glossy Wet Stone vs Matte Fluffy Snow
ramp_wet_rough = nodes.new("ShaderNodeValToRGB")
ramp_wet_rough.location = (150, -50)
ramp_wet_rough.color_ramp.elements[0].position = 0.3
ramp_wet_rough.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1.0)
ramp_wet_rough.color_ramp.elements[1].position = 0.75
ramp_wet_rough.color_ramp.elements[1].color = (0.14, 0.14, 0.14, 1.0)
links.new(noise_granite.outputs["Fac"], ramp_wet_rough.inputs["Fac"])

mix_rough = nodes.new("ShaderNodeMix")
mix_rough.location = (420, -50)
mix_rough.data_type = "FLOAT"
mix_rough.inputs[3].default_value = 0.92  # Matte fluffy snow
links.new(ramp_snow.outputs["Color"], mix_rough.inputs["Factor"])
links.new(ramp_wet_rough.outputs["Color"], mix_rough.inputs[2])
links.new(mix_rough.outputs[0], bsdf.inputs["Roughness"])

# Icy wet glaze (Coat Weight) on exposed stone only
inv_snow = nodes.new("ShaderNodeMath")
inv_snow.location = (250, -180)
inv_snow.operation = "SUBTRACT"
inv_snow.inputs[0].default_value = 1.0
links.new(ramp_snow.outputs["Color"], inv_snow.inputs[1])

mul_coat = nodes.new("ShaderNodeMath")
mul_coat.location = (420, -180)
mul_coat.operation = "MULTIPLY"
mul_coat.inputs[1].default_value = 0.7
links.new(inv_snow.outputs["Value"], mul_coat.inputs[0])
links.new(mul_coat.outputs["Value"], bsdf.inputs["Coat Weight"])
bsdf.inputs["Coat Roughness"].default_value = 0.04

# Subtle Subsurface on snow
mul_sss = nodes.new("ShaderNodeMath")
mul_sss.location = (420, -280)
mul_sss.operation = "MULTIPLY"
mul_sss.inputs[1].default_value = 0.15
links.new(ramp_snow.outputs["Color"], mul_sss.inputs[0])
links.new(mul_sss.outputs["Value"], bsdf.inputs["Subsurface Weight"])

# 6. Bump: Deep Mortar + Granite Micro-bump vs Fine Granular Snow
mul_granite_bump = nodes.new("ShaderNodeMath")
mul_granite_bump.location = (-250, -450)
mul_granite_bump.operation = "MULTIPLY"
mul_granite_bump.inputs[1].default_value = 0.10
links.new(noise_granite.outputs["Fac"], mul_granite_bump.inputs[0])

add_stone_height = nodes.new("ShaderNodeMath")
add_stone_height.location = (-50, -400)
add_stone_height.operation = "ADD"
links.new(ramp_paver.outputs["Color"], add_stone_height.inputs[0])
links.new(mul_granite_bump.outputs["Value"], add_stone_height.inputs[1])

# Fine granular snow noise
noise_snow_grain = nodes.new("ShaderNodeTexNoise")
noise_snow_grain.location = (-250, -600)
noise_snow_grain.inputs["Scale"].default_value = 55.0
noise_snow_grain.inputs["Detail"].default_value = 8.0
links.new(mapping.outputs["Vector"], noise_snow_grain.inputs["Vector"])

mul_snow_grain = nodes.new("ShaderNodeMath")
mul_snow_grain.location = (-50, -600)
mul_snow_grain.operation = "MULTIPLY_ADD"
mul_snow_grain.inputs[1].default_value = 0.08
mul_snow_grain.inputs[2].default_value = 0.35
links.new(noise_snow_grain.outputs["Fac"], mul_snow_grain.inputs[0])

mix_height = nodes.new("ShaderNodeMix")
mix_height.location = (180, -450)
mix_height.data_type = "FLOAT"
links.new(ramp_snow.outputs["Color"], mix_height.inputs["Factor"])
links.new(add_stone_height.outputs["Value"], mix_height.inputs[2])
links.new(mul_snow_grain.outputs[0], mix_height.inputs[3])

bump = nodes.new("ShaderNodeBump")
bump.location = (420, -380)
bump.inputs["Strength"].default_value = 0.75
bump.inputs["Distance"].default_value = 0.04
links.new(mix_height.outputs[0], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
