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

# Output
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Metallic"].default_value = 0.85
bsdf.inputs["Roughness"].default_value = 0.18
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.05
bsdf.inputs["Coat IOR"].default_value = 1.55
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Layer Weight for view-angle iridescence (higher Blend pushes grazing shift inward)
layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-350, 200)
layer_weight.inputs["Blend"].default_value = 0.62

# ColorRamp: Emerald Green -> Teal -> Deep Blue -> Violet
ramp = nodes.new(type="ShaderNodeValToRGB")
ramp.location = (-100, 200)
cr = ramp.color_ramp
cr.interpolation = 'EASE'

# Configure stops so violet is clearly visible along grazing edges
cr.elements[0].position = 0.15
cr.elements[0].color = (0.012, 0.36, 0.11, 1.0)  # Emerald green

cr.elements[1].position = 0.78
cr.elements[1].color = (0.42, 0.03, 0.55, 1.0)  # Rich violet at grazing angles

e1 = cr.elements.new(0.40)
e1.color = (0.01, 0.24, 0.30, 1.0)  # Teal transition

e2 = cr.elements.new(0.58)
e2.color = (0.05, 0.08, 0.45, 1.0)  # Iridescent blue

links.new(layer_weight.outputs["Facing"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle chitinous micro-pitting via Object coordinates + Noise + Bump
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, -200)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, -200)
noise.inputs["Scale"].default_value = 55.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-100, -200)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.01

links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
