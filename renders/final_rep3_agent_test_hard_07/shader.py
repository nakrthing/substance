import bpy

# Create or replace material
mat_name = "LichenLimestoneCliff"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-1200, 0)

# Mapping for stretched sedimentary bands
mapping_sed = nodes.new(type="ShaderNodeMapping")
mapping_sed.location = (-950, 250)
mapping_sed.inputs["Scale"].default_value = (1.0, 1.0, 6.5)
links.new(tex_coord.outputs["Object"], mapping_sed.inputs["Vector"])

# Sedimentary Noise
noise_sed = nodes.new(type="ShaderNodeTexNoise")
noise_sed.location = (-700, 250)
noise_sed.inputs["Scale"].default_value = 3.8
noise_sed.inputs["Detail"].default_value = 10.0
noise_sed.inputs["Roughness"].default_value = 0.7
noise_sed.inputs["Distortion"].default_value = 0.45
links.new(mapping_sed.outputs["Vector"], noise_sed.inputs["Vector"])

# Sedimentary Color Ramp (higher contrast pale beige & warm tan bands)
ramp_sed = nodes.new(type="ShaderNodeValToRGB")
ramp_sed.location = (-450, 250)
elems = ramp_sed.color_ramp.elements
elems[0].position = 0.28
elems[0].color = (0.36, 0.31, 0.24, 1.0)
e_mid1 = elems.new(0.45)
e_mid1.color = (0.62, 0.56, 0.46, 1.0)
e_mid2 = elems.new(0.60)
e_mid2.color = (0.44, 0.39, 0.31, 1.0)
elems[1].position = 0.76
elems[1].color = (0.80, 0.75, 0.65, 1.0)
links.new(noise_sed.outputs["Fac"], ramp_sed.inputs["Fac"])

# Perturb coordinates for organic lichen colonies
noise_warp = nodes.new(type="ShaderNodeTexNoise")
noise_warp.location = (-950, -150)
noise_warp.inputs["Scale"].default_value = 4.5
noise_warp.inputs["Detail"].default_value = 5.0
links.new(tex_coord.outputs["Object"], noise_warp.inputs["Vector"])

mix_warp = nodes.new(type="ShaderNodeMix")
mix_warp.data_type = "VECTOR"
mix_warp.location = (-720, -150)
mix_warp.inputs["Factor"].default_value = 0.16
links.new(tex_coord.outputs["Object"], mix_warp.inputs["A"])
links.new(noise_warp.outputs["Color"], mix_warp.inputs["B"])

# Voronoi for lichen colonies
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-500, -150)
voronoi.feature = "F1"
voronoi.distance = "EUCLIDEAN"
voronoi.inputs["Scale"].default_value = 6.0
voronoi.inputs["Randomness"].default_value = 1.0
links.new(mix_warp.outputs["Result"], voronoi.inputs["Vector"])

# Sharpened Lichen Mask Color Ramp for defined colonies
ramp_lichen_mask = nodes.new(type="ShaderNodeValToRGB")
ramp_lichen_mask.location = (-280, -150)
m_elems = ramp_lichen_mask.color_ramp.elements
m_elems[0].position = 0.30
m_elems[0].color = (1.0, 1.0, 1.0, 1.0)
m_elems[1].position = 0.38
m_elems[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], ramp_lichen_mask.inputs["Fac"])

# Lichen Color Detail (powdery yellow-green)
noise_lichen = nodes.new(type="ShaderNodeTexNoise")
noise_lichen.location = (-500, -400)
noise_lichen.inputs["Scale"].default_value = 42.0
noise_lichen.inputs["Detail"].default_value = 12.0
noise_lichen.inputs["Roughness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], noise_lichen.inputs["Vector"])

ramp_lichen_col = nodes.new(type="ShaderNodeValToRGB")
ramp_lichen_col.location = (-280, -400)
l_elems = ramp_lichen_col.color_ramp.elements
l_elems[0].position = 0.25
l_elems[0].color = (0.20, 0.27, 0.07, 1.0)
l_mid = l_elems.new(0.52)
l_mid.color = (0.58, 0.66, 0.20, 1.0)
l_elems[1].position = 0.80
l_elems[1].color = (0.76, 0.78, 0.40, 1.0)
links.new(noise_lichen.outputs["Fac"], ramp_lichen_col.inputs["Fac"])

# Mix Limestone and Lichen Base Color
mix_col = nodes.new(type="ShaderNodeMix")
mix_col.data_type = "RGBA"
mix_col.location = (100, 100)
links.new(ramp_lichen_mask.outputs["Color"], mix_col.inputs["Factor"])
links.new(ramp_sed.outputs["Color"], mix_col.inputs["A"])
links.new(ramp_lichen_col.outputs["Color"], mix_col.inputs["B"])
links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness (matte limestone + powdery lichen)
mix_rough = nodes.new(type="ShaderNodeMix")
mix_rough.data_type = "FLOAT"
mix_rough.location = (100, -120)
mix_rough.inputs["A"].default_value = 0.82
mix_rough.inputs["B"].default_value = 0.96
links.new(ramp_lichen_mask.outputs["Color"], mix_rough.inputs["Factor"])
links.new(mix_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Multi-scale Bump: Macro sedimentary + Micro gritty rock/lichen
noise_grit = nodes.new(type="ShaderNodeTexNoise")
noise_grit.location = (-500, -650)
noise_grit.inputs["Scale"].default_value = 55.0
noise_grit.inputs["Detail"].default_value = 14.0
noise_grit.inputs["Roughness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], noise_grit.inputs["Vector"])

bump_macro = nodes.new(type="ShaderNodeBump")
bump_macro.location = (100, -350)
bump_macro.inputs["Strength"].default_value = 0.65
bump_macro.inputs["Distance"].default_value = 0.08
links.new(noise_sed.outputs["Fac"], bump_macro.inputs["Height"])

bump_micro = nodes.new(type="ShaderNodeBump")
bump_micro.location = (320, -350)
bump_micro.inputs["Strength"].default_value = 0.85
bump_micro.inputs["Distance"].default_value = 0.025
links.new(noise_grit.outputs["Fac"], bump_micro.inputs["Height"])
links.new(bump_macro.outputs["Normal"], bump_micro.inputs["Normal"])
links.new(bump_micro.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
