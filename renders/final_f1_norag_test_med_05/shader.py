import bpy

# Clear existing materials on ShaderBall or create new one
mat_name = "PebbledReptileLeather"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Coat Weight"].default_value = 0.15
bsdf.inputs["Coat Roughness"].default_value = 0.25
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# 1. Coordinates with subtle Noise distortion
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

noise_warp = nodes.new("ShaderNodeTexNoise")
noise_warp.location = (-700, -180)
noise_warp.inputs["Scale"].default_value = 4.5
noise_warp.inputs["Detail"].default_value = 2.0
links.new(tex_coord.outputs["Object"], noise_warp.inputs["Vector"])

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-500, 0)
mix_vec.inputs["Factor"].default_value = 0.06
links.new(tex_coord.outputs["Object"], mix_vec.inputs["A"])
links.new(noise_warp.outputs["Color"], mix_vec.inputs["B"])

# 2. Voronoi F1 for pebbled reptile scales
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-300, 100)
voronoi.feature = "F1"
voronoi.distance = "EUCLIDEAN"
voronoi.inputs["Scale"].default_value = 24.0
voronoi.inputs["Randomness"].default_value = 0.85
links.new(mix_vec.outputs["Result"], voronoi.inputs["Vector"])

# 3. Color Ramp for dark olive, moss, and deep brown-black crevices
color_ramp = nodes.new("ShaderNodeValToRGB")
color_ramp.location = (0, 260)
cr_elems = color_ramp.color_ramp.elements
cr_elems[0].position = 0.0
cr_elems[0].color = (0.11, 0.15, 0.06, 1.0)  # Moss / olive highlight
cr_elems[1].position = 0.82
cr_elems[1].color = (0.008, 0.008, 0.005, 1.0)  # Deep brown-black crevice

e1 = color_ramp.color_ramp.elements.new(0.32)
e1.color = (0.055, 0.085, 0.035, 1.0)  # Dark olive

e2 = color_ramp.color_ramp.elements.new(0.60)
e2.color = (0.022, 0.032, 0.014, 1.0)  # Deep olive-brown

links.new(voronoi.outputs["Distance"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# 4. Roughness variation (burnished scale tops, matte crevices)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (0, 0)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 0.75
rough_map.inputs["To Min"].default_value = 0.30
rough_map.inputs["To Max"].default_value = 0.68
rough_map.clamp = True
links.new(voronoi.outputs["Distance"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# 5. Surface Bump: Pebble profile + fine leather micro-grain
pebble_ramp = nodes.new("ShaderNodeValToRGB")
pebble_ramp.location = (0, -240)
pebble_ramp.color_ramp.interpolation = "EASE"
p_elems = pebble_ramp.color_ramp.elements
p_elems[0].position = 0.0
p_elems[0].color = (1.0, 1.0, 1.0, 1.0)  # Raised scale center
p_elems[1].position = 0.68
p_elems[1].color = (0.0, 0.0, 0.0, 1.0)  # Crevice
links.new(voronoi.outputs["Distance"], pebble_ramp.inputs["Fac"])

fine_noise = nodes.new("ShaderNodeTexNoise")
fine_noise.location = (-300, -420)
fine_noise.inputs["Scale"].default_value = 140.0
fine_noise.inputs["Detail"].default_value = 6.0
fine_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], fine_noise.inputs["Vector"])

bump_fine = nodes.new("ShaderNodeBump")
bump_fine.location = (220, -400)
bump_fine.inputs["Strength"].default_value = 0.12
bump_fine.inputs["Distance"].default_value = 0.003
links.new(fine_noise.outputs["Fac"], bump_fine.inputs["Height"])

bump_pebble = nodes.new("ShaderNodeBump")
bump_pebble.location = (400, -240)
bump_pebble.inputs["Strength"].default_value = 0.65
bump_pebble.inputs["Distance"].default_value = 0.015
links.new(pebble_ramp.outputs["Color"], bump_pebble.inputs["Height"])
links.new(bump_fine.outputs["Normal"], bump_pebble.inputs["Normal"])
links.new(bump_pebble.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
