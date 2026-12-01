import bpy

# Create or reuse material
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
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.48
bsdf.inputs["Coat Weight"].default_value = 0.25
bsdf.inputs["Coat Roughness"].default_value = 0.35
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
mapping.inputs["Scale"].default_value = (12.0, 12.0, 12.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise warp for organic scale shapes
noise_warp = nodes.new(type="ShaderNodeTexNoise")
noise_warp.location = (-400, -180)
noise_warp.inputs["Scale"].default_value = 1.8
noise_warp.inputs["Detail"].default_value = 4.0
noise_warp.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_warp.inputs["Vector"])

mix_warp = nodes.new(type="ShaderNodeMix")
mix_warp.data_type = "VECTOR"
mix_warp.location = (-200, 0)
mix_warp.inputs["Factor"].default_value = 0.12
links.new(mapping.outputs["Vector"], mix_warp.inputs["A"])
links.new(noise_warp.outputs["Color"], mix_warp.inputs["B"])

# Voronoi F1 for pebbled reptile scales
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (0, 0)
voronoi.feature = "F1"
voronoi.distance = "EUCLIDEAN"
voronoi.inputs["Scale"].default_value = 1.0
voronoi.inputs["Randomness"].default_value = 0.85
links.new(mix_warp.outputs["Result"], voronoi.inputs["Vector"])

# Color Ramp for dark olive tones & deep brown-green crevices
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (250, 220)
cr_elems = color_ramp.color_ramp.elements
cr_elems[0].position = 0.0
cr_elems[0].color = (0.065, 0.085, 0.032, 1.0)  # Dark olive scale center
cr_elems[1].position = 0.62
cr_elems[1].color = (0.015, 0.020, 0.008, 1.0)  # Deep brown-green crevice

mid_elem = color_ramp.color_ramp.elements.new(0.38)
mid_elem.color = (0.042, 0.056, 0.020, 1.0)  # Mid olive transition

links.new(voronoi.outputs["Distance"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Roughness Ramp (smoother scale tops, rougher crevices)
rough_ramp = nodes.new(type="ShaderNodeValToRGB")
rough_ramp.location = (250, -40)
rr_elems = rough_ramp.color_ramp.elements
rr_elems[0].position = 0.0
rr_elems[0].color = (0.34, 0.34, 0.34, 1.0)
rr_elems[1].position = 0.65
rr_elems[1].color = (0.76, 0.76, 0.76, 1.0)

links.new(voronoi.outputs["Distance"], rough_ramp.inputs["Fac"])
links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

# Bump (invert=True so F1 cell centers are raised)
bump = nodes.new(type="ShaderNodeBump")
bump.location = (320, -280)
bump.invert = True
bump.inputs["Strength"].default_value = 0.65
bump.inputs["Distance"].default_value = 0.02
links.new(voronoi.outputs["Distance"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
