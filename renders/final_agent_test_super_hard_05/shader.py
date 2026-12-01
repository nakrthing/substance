import bpy

mat = bpy.data.materials.get("SnowyCobblestone")
if mat is None:
    mat = bpy.data.materials.new(name="SnowyCobblestone")
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (1200, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (850, 0)
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1200, 0)

# Voronoi for cobblestone pavers (Distance to Edge & F1)
vor_edge = nodes.new("ShaderNodeTexVoronoi")
vor_edge.location = (-900, 200)
vor_edge.feature = "DISTANCE_TO_EDGE"
vor_edge.inputs["Scale"].default_value = 5.5
vor_edge.inputs["Randomness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], vor_edge.inputs["Vector"])

vor_f1 = nodes.new("ShaderNodeTexVoronoi")
vor_f1.location = (-900, -100)
vor_f1.feature = "F1"
vor_f1.inputs["Scale"].default_value = 5.5
vor_f1.inputs["Randomness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], vor_f1.inputs["Vector"])

# Softened, rounded stone height profile from Distance to Edge
stone_ramp = nodes.new("ShaderNodeValToRGB")
stone_ramp.location = (-650, 200)
stone_ramp.color_ramp.interpolation = "EASE"
stone_ramp.color_ramp.elements[0].position = 0.02
stone_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
stone_ramp.color_ramp.elements[1].position = 0.26
stone_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(vor_edge.outputs["Distance"], stone_ramp.inputs["Fac"])

# Granite Noise for stone surface & color
granite_noise = nodes.new("ShaderNodeTexNoise")
granite_noise.location = (-900, -400)
granite_noise.inputs["Scale"].default_value = 28.0
granite_noise.inputs["Detail"].default_value = 8.0
granite_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], granite_noise.inputs["Vector"])

granite_ramp = nodes.new("ShaderNodeValToRGB")
granite_ramp.location = (-650, -400)
granite_ramp.color_ramp.elements[0].position = 0.25
granite_ramp.color_ramp.elements[0].color = (0.07, 0.08, 0.09, 1.0)
granite_ramp.color_ramp.elements[1].position = 0.78
granite_ramp.color_ramp.elements[1].color = (0.30, 0.29, 0.28, 1.0)
mid_el = granite_ramp.color_ramp.elements.new(0.52)
mid_el.color = (0.16, 0.17, 0.19, 1.0)
links.new(granite_noise.outputs["Fac"], granite_ramp.inputs["Fac"])

# Per-stone color variation
stone_tint = nodes.new("ShaderNodeMix")
stone_tint.data_type = "RGBA"
stone_tint.blend_type = "MULTIPLY"
stone_tint.location = (-350, -300)
stone_tint.inputs["Factor"].default_value = 0.35
links.new(granite_ramp.outputs["Color"], stone_tint.inputs["A"])
links.new(vor_f1.outputs["Color"], stone_tint.inputs["B"])

# Mortar mask (where Distance to Edge is very small)
mortar_ramp = nodes.new("ShaderNodeValToRGB")
mortar_ramp.location = (-650, 0)
mortar_ramp.color_ramp.elements[0].position = 0.015
mortar_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
mortar_ramp.color_ramp.elements[1].position = 0.055
mortar_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(vor_edge.outputs["Distance"], mortar_ramp.inputs["Fac"])

stone_mortar_col = nodes.new("ShaderNodeMix")
stone_mortar_col.data_type = "RGBA"
stone_mortar_col.location = (-100, -200)
stone_mortar_col.inputs["A"].default_value = (0.035, 0.035, 0.04, 1.0)
links.new(mortar_ramp.outputs["Color"], stone_mortar_col.inputs["Factor"])
links.new(stone_tint.outputs["Result"], stone_mortar_col.inputs["B"])

# Snow Mask: Ambient Occlusion + Upper Z-Normal + Noise
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-650, 500)
ao.samples = 16
ao.only_local = True
ao.inputs["Distance"].default_value = 0.55

ao_inv = nodes.new("ShaderNodeMath")
ao_inv.operation = "SUBTRACT"
ao_inv.location = (-450, 500)
ao_inv.inputs[0].default_value = 1.0
links.new(ao.outputs["AO"], ao_inv.inputs[1])

geom = nodes.new("ShaderNodeNewGeometry")
geom.location = (-850, 700)

sep_n = nodes.new("ShaderNodeSeparateXYZ")
sep_n.location = (-650, 700)
links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

z_ramp = nodes.new("ShaderNodeValToRGB")
z_ramp.location = (-450, 700)
z_ramp.color_ramp.elements[0].position = 0.10
z_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
z_ramp.color_ramp.elements[1].position = 0.55
z_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(sep_n.outputs["Z"], z_ramp.inputs["Fac"])

# Crevice mask from mortar + AO
crevice_inv = nodes.new("ShaderNodeMath")
crevice_inv.operation = "SUBTRACT"
crevice_inv.location = (-450, 320)
crevice_inv.inputs[0].default_value = 1.0
links.new(mortar_ramp.outputs["Color"], crevice_inv.inputs[1])

snow_base = nodes.new("ShaderNodeMath")
snow_base.operation = "MAXIMUM"
snow_base.location = (-250, 450)
links.new(ao_inv.outputs["Value"], snow_base.inputs[0])
links.new(crevice_inv.outputs["Value"], snow_base.inputs[1])

snow_upper = nodes.new("ShaderNodeMath")
snow_upper.operation = "MULTIPLY"
snow_upper.location = (-50, 550)
links.new(snow_base.outputs["Value"], snow_upper.inputs[0])
links.new(z_ramp.outputs["Color"], snow_upper.inputs[1])

snow_noise = nodes.new("ShaderNodeTexNoise")
snow_noise.location = (-450, 900)
snow_noise.inputs["Scale"].default_value = 14.0
snow_noise.inputs["Detail"].default_value = 8.0
snow_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], snow_noise.inputs["Vector"])

# Add noise to snow_upper so snow accumulates organically in pockets and spills onto edges
snow_mod = nodes.new("ShaderNodeMath")
snow_mod.operation = "MULTIPLY_ADD"
snow_mod.location = (150, 600)
snow_mod.inputs[1].default_value = 0.45
links.new(snow_noise.outputs["Fac"], snow_mod.inputs[0])
links.new(snow_upper.outputs["Value"], snow_mod.inputs[2])

snow_mask = nodes.new("ShaderNodeValToRGB")
snow_mask.location = (350, 600)
snow_mask.color_ramp.elements[0].position = 0.42
snow_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
snow_mask.color_ramp.elements[1].position = 0.60
snow_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(snow_mod.outputs["Value"], snow_mask.inputs["Fac"])

# Final Base Color: Stone/Mortar vs Crisp White Powdery Snow
final_col = nodes.new("ShaderNodeMix")
final_col.data_type = "RGBA"
final_col.location = (600, 200)
final_col.inputs["B"].default_value = (0.96, 0.98, 1.0, 1.0)
links.new(snow_mask.outputs["Color"], final_col.inputs["Factor"])
links.new(stone_mortar_col.outputs["Result"], final_col.inputs["A"])
links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness: Icy glossy wet stone (0.08 - 0.24) vs Matte fluffy snow (0.90)
stone_rough = nodes.new("ShaderNodeMapRange")
stone_rough.location = (200, -100)
stone_rough.inputs["From Min"].default_value = 0.2
stone_rough.inputs["From Max"].default_value = 0.8
stone_rough.inputs["To Min"].default_value = 0.08
stone_rough.inputs["To Max"].default_value = 0.24
links.new(granite_noise.outputs["Fac"], stone_rough.inputs["Value"])

final_rough = nodes.new("ShaderNodeMix")
final_rough.data_type = "FLOAT"
final_rough.location = (600, -50)
final_rough.inputs["B"].default_value = 0.90
links.new(snow_mask.outputs["Color"], final_rough.inputs["Factor"])
links.new(stone_rough.outputs["Result"], final_rough.inputs["A"])
links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle icy Coat on exposed stone
coat_inv = nodes.new("ShaderNodeMath")
coat_inv.operation = "SUBTRACT"
coat_inv.location = (350, -250)
coat_inv.inputs[0].default_value = 1.0
links.new(snow_mask.outputs["Color"], coat_inv.inputs[1])

coat_weight = nodes.new("ShaderNodeMath")
coat_weight.operation = "MULTIPLY"
coat_weight.location = (600, -250)
coat_weight.inputs[1].default_value = 0.35
links.new(coat_inv.outputs["Value"], coat_weight.inputs[0])
links.new(coat_weight.outputs["Value"], bsdf.inputs["Coat Weight"])
bsdf.inputs["Coat Roughness"].default_value = 0.05

# Subtle SSS on snow
sss_weight = nodes.new("ShaderNodeMath")
sss_weight.operation = "MULTIPLY"
sss_weight.location = (600, -400)
sss_weight.inputs[1].default_value = 0.25
links.new(snow_mask.outputs["Color"], sss_weight.inputs[0])
links.new(sss_weight.outputs["Value"], bsdf.inputs["Subsurface Weight"])

# Deep mortar + granite micro-bump + powdery snow bump
stone_granite_bump = nodes.new("ShaderNodeMath")
stone_granite_bump.operation = "MULTIPLY_ADD"
stone_granite_bump.location = (100, -450)
stone_granite_bump.inputs[1].default_value = 0.10
links.new(granite_noise.outputs["Fac"], stone_granite_bump.inputs[0])
links.new(stone_ramp.outputs["Color"], stone_granite_bump.inputs[2])

snow_bump_height = nodes.new("ShaderNodeMath")
snow_bump_height.operation = "MULTIPLY_ADD"
snow_bump_height.location = (100, -620)
snow_bump_height.inputs[1].default_value = 0.08
snow_bump_height.inputs[2].default_value = 0.35
links.new(snow_noise.outputs["Fac"], snow_bump_height.inputs[0])

final_bump_height = nodes.new("ShaderNodeMix")
final_bump_height.data_type = "FLOAT"
final_bump_height.location = (350, -520)
links.new(snow_mask.outputs["Color"], final_bump_height.inputs["Factor"])
links.new(stone_granite_bump.outputs["Value"], final_bump_height.inputs["A"])
links.new(snow_bump_height.outputs["Value"], final_bump_height.inputs["B"])

bump = nodes.new("ShaderNodeBump")
bump.location = (600, -550)
bump.inputs["Strength"].default_value = 0.85
bump.inputs["Distance"].default_value = 0.08
links.new(final_bump_height.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
