import bpy

# Create or reuse material
mat_name = "Pearlescent_Beetle_Carapace"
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
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Metallic"].default_value = 0.78
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.04
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Iridescence via Layer Weight -> Color Ramp
layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-500, 250)
layer_weight.inputs["Blend"].default_value = 0.52

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-260, 250)
cr = color_ramp.color_ramp
cr.interpolation = 'B_SPLINE'

# Configure vibrant stops: emerald green -> teal -> blue-violet -> magenta-violet
cr.elements[0].position = 0.0
cr.elements[0].color = (0.03, 0.65, 0.22, 1.0)

e1 = cr.elements.new(0.35)
e1.color = (0.02, 0.55, 0.45, 1.0)

e2 = cr.elements.new(0.60)
e2.color = (0.22, 0.08, 0.75, 1.0)

cr.elements[1].position = 0.82
cr.elements[1].color = (0.72, 0.06, 0.58, 1.0)

links.new(layer_weight.outputs["Facing"], color_ramp.inputs["Fac"])

# Micro-cellular chitin pattern (Voronoi + Noise)
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-500, -50)
voronoi.inputs["Scale"].default_value = 110.0
links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])

# Remap Voronoi distance to subtle [0.85, 1.0] so it doesn't darken the iridescence
map_vor = nodes.new(type="ShaderNodeMapRange")
map_vor.location = (-280, -50)
map_vor.inputs["From Min"].default_value = 0.0
map_vor.inputs["From Max"].default_value = 1.0
map_vor.inputs["To Min"].default_value = 0.85
map_vor.inputs["To Max"].default_value = 1.0
links.new(voronoi.outputs["Distance"], map_vor.inputs["Value"])

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-500, -280)
noise.inputs["Scale"].default_value = 35.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Subtle multiply blend of remapped Voronoi into iridescent color
mix_chitin = nodes.new(type="ShaderNodeMix")
mix_chitin.data_type = 'RGBA'
mix_chitin.blend_type = 'MULTIPLY'
mix_chitin.location = (20, 180)
mix_chitin.inputs["Factor"].default_value = 0.35
links.new(color_ramp.outputs["Color"], mix_chitin.inputs["A"])
links.new(map_vor.outputs["Result"], mix_chitin.inputs["B"])
links.new(mix_chitin.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness variation (0.12 - 0.22)
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-180, -180)
map_rough.inputs["From Min"].default_value = 0.2
map_rough.inputs["From Max"].default_value = 0.8
map_rough.inputs["To Min"].default_value = 0.12
map_rough.inputs["To Max"].default_value = 0.22
links.new(noise.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle Bump for organic exoskeleton micro-texture
bump = nodes.new(type="ShaderNodeBump")
bump.location = (20, -280)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.005
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
