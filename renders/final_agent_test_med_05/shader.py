import bpy

# Create or get material
mat_name = "ReptileScaleLeather"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.48
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Slight Noise distortion for organic scale shapes
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-600, -180)
noise.inputs["Scale"].default_value = 6.0
noise.inputs["Detail"].default_value = 4.0
noise.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

# Mix Object coords with Noise
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-400, 0)
mix_vec.inputs["Factor"].default_value = 0.06
links.new(tex_coord.outputs["Object"], mix_vec.inputs["A"])
links.new(noise.outputs["Color"], mix_vec.inputs["B"])

# Voronoi Texture (F1) for pebbled reptile scales
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-180, 0)
voronoi.feature = "F1"
voronoi.distance = "EUCLIDEAN"
voronoi.inputs["Scale"].default_value = 18.0
voronoi.inputs["Randomness"].default_value = 0.85
links.new(mix_vec.outputs["Result"], voronoi.inputs["Vector"])

# Color Ramp for dark olive-green and brown tones
color_ramp = nodes.new("ShaderNodeValToRGB")
color_ramp.location = (100, 180)
cr = color_ramp.color_ramp
cr.interpolation = "EASE"
# Dark olive/brown crevices (high distance) vs slightly lighter olive scale centers (low distance)
cr.elements[0].position = 0.15
cr.elements[0].color = (0.095, 0.125, 0.055, 1.0)  # Olive green center
cr.elements[1].position = 0.65
cr.elements[1].color = (0.028, 0.032, 0.018, 1.0)  # Deep dark olive-brown edge

e_mid = cr.elements.new(0.42)
e_mid.color = (0.058, 0.072, 0.032, 1.0)  # Mid olive

links.new(voronoi.outputs["Distance"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Roughness variation (0.35 - 0.55)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (100, -40)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.35
map_rough.inputs["To Max"].default_value = 0.55
links.new(voronoi.outputs["Distance"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Bump from Voronoi F1 Distance (inverted so scale centers are raised)
map_bump = nodes.new("ShaderNodeMapRange")
map_bump.location = (100, -280)
map_bump.inputs["From Min"].default_value = 0.0
map_bump.inputs["From Max"].default_value = 0.75
map_bump.inputs["To Min"].default_value = 1.0
map_bump.inputs["To Max"].default_value = 0.0
links.new(voronoi.outputs["Distance"], map_bump.inputs["Value"])

bump = nodes.new("ShaderNodeBump")
bump.location = (350, -240)
bump.inputs["Strength"].default_value = 0.65
bump.inputs["Distance"].default_value = 0.015
links.new(map_bump.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
