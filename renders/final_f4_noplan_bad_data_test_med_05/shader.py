import bpy

# Ensure we have a clean material
mat_name = "ReptileScaleLeather"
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
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Roughness"].default_value = 0.42
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

# Voronoi Texture (F1 cells)
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-350, 0)
voronoi.feature = 'F1'
voronoi.distance = 'EUCLIDEAN'
voronoi.inputs["Scale"].default_value = 28.0
voronoi.inputs["Randomness"].default_value = 0.85
links.new(tex_coord.outputs["Object"], voronoi.inputs["Vector"])

# Color Ramp for dark olive tones
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-50, 150)
ramp = color_ramp.color_ramp
# Element 0: cell center (raised scale peak) -> dark olive
ramp.elements[0].position = 0.0
ramp.elements[0].color = (0.065, 0.085, 0.032, 1.0)
# Element 1: cell border (crevice) -> very dark olive-brown
ramp.elements[1].position = 0.65
ramp.elements[1].color = (0.015, 0.022, 0.008, 1.0)

links.new(voronoi.outputs["Distance"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Bump node (invert=True so cell centers bulge outward like pebbled scales)
bump = nodes.new(type="ShaderNodeBump")
bump.location = (0, -150)
bump.invert = True
bump.inputs["Strength"].default_value = 0.65
bump.inputs["Distance"].default_value = 0.02
links.new(voronoi.outputs["Distance"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
