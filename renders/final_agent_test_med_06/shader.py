import bpy

# Ensure material exists or create a new one
mat_name = "Pearlescent_Beetle_Carapace"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (700, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (380, 0)
bsdf.inputs["Metallic"].default_value = 0.85
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.03
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Layer Weight for iridescence
layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-280, 220)
layer_weight.inputs["Blend"].default_value = 0.60

# Color Ramp: Bright Emerald Green -> Teal -> Blue-Violet -> Bright Violet
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-40, 220)
cr = color_ramp.color_ramp
cr.interpolation = "EASE"

# Configure stops
cr.elements[0].position = 0.0
cr.elements[0].color = (0.03, 0.65, 0.22, 1.0)  # Bright emerald green

e1 = cr.elements.new(0.38)
e1.color = (0.02, 0.45, 0.52, 1.0)  # Teal

e2 = cr.elements.new(0.62)
e2.color = (0.15, 0.12, 0.65, 1.0)  # Blue-violet

cr.elements[1].position = 0.85
cr.elements[1].color = (0.58, 0.08, 0.72, 1.0)  # Bright violet

links.new(layer_weight.outputs["Facing"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Texture Coordinates (Object space)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-650, -120)

# Noise Texture for subtle roughness variation
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-400, -40)
noise.inputs["Scale"].default_value = 45.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

map_range = nodes.new(type="ShaderNodeMapRange")
map_range.location = (-160, -40)
map_range.inputs["From Min"].default_value = 0.25
map_range.inputs["From Max"].default_value = 0.75
map_range.inputs["To Min"].default_value = 0.12
map_range.inputs["To Max"].default_value = 0.22
links.new(noise.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])

# Voronoi Texture for micro-scale chitinous bump
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-400, -280)
voronoi.inputs["Scale"].default_value = 120.0
links.new(tex_coord.outputs["Object"], voronoi.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (80, -240)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.005
links.new(voronoi.outputs["Distance"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
