import bpy

# Create or replace material
mat_name = "ReptileScaleLeather"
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
bsdf.inputs["IOR"].default_value = 1.48
bsdf.inputs["Coat Weight"].default_value = 0.18
bsdf.inputs["Coat Roughness"].default_value = 0.25
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Organic warp with Noise Texture
warp_noise = nodes.new("ShaderNodeTexNoise")
warp_noise.location = (-500, -180)
warp_noise.inputs["Scale"].default_value = 6.0
warp_noise.inputs["Detail"].default_value = 3.0
warp_noise.inputs["Roughness"].default_value = 0.5
links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

warp_mix = nodes.new("ShaderNodeMix")
warp_mix.data_type = "VECTOR"
warp_mix.location = (-300, 0)
warp_mix.inputs["Factor"].default_value = 0.06
links.new(mapping.outputs["Vector"], warp_mix.inputs["A"])
links.new(warp_noise.outputs["Color"], warp_mix.inputs["B"])

# Voronoi Texture (F1) for reptile scales
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-100, 100)
voronoi.feature = "F1"
voronoi.distance = "EUCLIDEAN"
voronoi.inputs["Scale"].default_value = 14.0
voronoi.inputs["Randomness"].default_value = 0.85
links.new(warp_mix.outputs["Result"], voronoi.inputs["Vector"])

# ColorRamp for dark olive-green & crevice-brown tones
color_ramp = nodes.new("ShaderNodeValToRGB")
color_ramp.location = (180, 260)
elems = color_ramp.color_ramp.elements
elems[0].position = 0.0
elems[0].color = (0.085, 0.115, 0.055, 1.0)  # Dark olive-green scale peak
elems[1].position = 0.80
elems[1].color = (0.018, 0.014, 0.009, 1.0)  # Dark crevice brown
e_mid = elems.new(0.45)
e_mid.color = (0.045, 0.065, 0.030, 1.0)     # Deeper olive
links.new(voronoi.outputs["Distance"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Roughness mapping: shinier scale peaks (low distance), rougher crevices (high distance)
rough_ramp = nodes.new("ShaderNodeValToRGB")
rough_ramp.location = (180, 20)
r_elems = rough_ramp.color_ramp.elements
r_elems[0].position = 0.05
r_elems[0].color = (0.28, 0.28, 0.28, 1.0)
r_elems[1].position = 0.78
r_elems[1].color = (0.68, 0.68, 0.68, 1.0)
links.new(voronoi.outputs["Distance"], rough_ramp.inputs["Fac"])
links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

# Height for Bump: invert Voronoi Distance so scale centers bulge outward, plus fine micro-grain
height_ramp = nodes.new("ShaderNodeValToRGB")
height_ramp.location = (120, -240)
h_elems = height_ramp.color_ramp.elements
h_elems[0].position = 0.0
h_elems[0].color = (1.0, 1.0, 1.0, 1.0)
h_elems[1].position = 0.78
h_elems[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], height_ramp.inputs["Fac"])

micro_noise = nodes.new("ShaderNodeTexNoise")
micro_noise.location = (-100, -440)
micro_noise.inputs["Scale"].default_value = 90.0
micro_noise.inputs["Detail"].default_value = 6.0
micro_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], micro_noise.inputs["Vector"])

height_mix = nodes.new("ShaderNodeMix")
height_mix.data_type = "FLOAT"
height_mix.location = (320, -320)
height_mix.inputs["Factor"].default_value = 0.12
links.new(height_ramp.outputs["Color"], height_mix.inputs["A"])
links.new(micro_noise.outputs["Fac"], height_mix.inputs["B"])

bump = nodes.new("ShaderNodeBump")
bump.location = (450, -320)
bump.inputs["Strength"].default_value = 0.55
bump.inputs["Distance"].default_value = 0.015
links.new(height_mix.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
