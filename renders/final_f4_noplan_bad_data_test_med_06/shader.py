import bpy

# Create or get material
mat = bpy.data.materials.get("PearlescentBeetleCarapace")
if mat is None:
    mat = bpy.data.materials.new(name="PearlescentBeetleCarapace")

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear default nodes
nodes.clear()

# Create Output and Principled BSDF
output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Metallic"].default_value = 0.85
bsdf.inputs["Roughness"].default_value = 0.10
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.025
bsdf.inputs["Coat IOR"].default_value = 1.6

links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

# Layer Weight for viewing angle (pearlescent shift)
layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-350, 150)
layer_weight.inputs["Blend"].default_value = 0.58

# Color Ramp for emerald green -> teal -> blue-violet -> violet
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-100, 150)
ramp = color_ramp.color_ramp
ramp.interpolation = "B_SPLINE"

# Configure stops for a more prominent violet shift at grazing angles
elements = ramp.elements
elements[0].position = 0.0
elements[0].color = (0.008, 0.24, 0.06, 1.0)  # Deep emerald green

elements[1].position = 0.72
elements[1].color = (0.45, 0.02, 0.55, 1.0)   # Rich violet at grazing angle

e_mid1 = ramp.elements.new(0.24)
e_mid1.color = (0.015, 0.45, 0.18, 1.0)       # Bright emerald / teal

e_mid2 = ramp.elements.new(0.48)
e_mid2.color = (0.08, 0.08, 0.55, 1.0)        # Deep indigo / blue-violet

links.new(layer_weight.outputs["Facing"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle organic micro-texture for carapace surface
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, -180)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, -180)
noise.inputs["Scale"].default_value = 120.0
noise.inputs["Detail"].default_value = 4.0
noise.inputs["Roughness"].default_value = 0.5

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-100, -180)
bump.inputs["Strength"].default_value = 0.025
bump.inputs["Distance"].default_value = 0.01

links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
