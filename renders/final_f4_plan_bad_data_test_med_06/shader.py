import bpy

# Create or replace material
mat_name = "PearlescentBeetleCarapace"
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
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 0.85
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.05
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Layer Weight -> Color Ramp (Emerald Green -> Teal -> Violet)
layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-300, 250)
layer_weight.inputs["Blend"].default_value = 0.55

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-50, 250)
ramp = color_ramp.color_ramp
ramp.interpolation = "EASE"

# Stop 0: Emerald Green (center)
ramp.elements[0].position = 0.0
ramp.elements[0].color = (0.02, 0.48, 0.16, 1.0)

# Stop 1: Deep Magenta-Violet (grazing edge)
ramp.elements[1].position = 0.85
ramp.elements[1].color = (0.55, 0.03, 0.55, 1.0)

# Middle stops: Teal -> Vibrant Violet
teal_elem = ramp.elements.new(0.38)
teal_elem.color = (0.01, 0.35, 0.48, 1.0)

violet_elem = ramp.elements.new(0.62)
violet_elem.color = (0.42, 0.04, 0.68, 1.0)

links.new(layer_weight.outputs["Facing"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Object-space Noise for chitin micro-texture & non-uniform roughness
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, -100)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, -100)
noise.inputs["Scale"].default_value = 80.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

# Roughness variation (0.12 - 0.22)
map_range = nodes.new(type="ShaderNodeMapRange")
map_range.location = (-50, -50)
map_range.inputs["From Min"].default_value = 0.2
map_range.inputs["From Max"].default_value = 0.8
map_range.inputs["To Min"].default_value = 0.12
map_range.inputs["To Max"].default_value = 0.22
links.new(noise.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle chitin micro-bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (-50, -250)
bump.inputs["Strength"].default_value = 0.08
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
