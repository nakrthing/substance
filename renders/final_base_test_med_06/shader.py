import bpy

mat = bpy.data.materials.new(name="Pearlescent_Beetle_Carapace")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

principled = nodes.new(type="ShaderNodeBsdfPrincipled")
principled.location = (250, 0)
principled.inputs["Metallic"].default_value = 0.82
principled.inputs["Roughness"].default_value = 0.14
principled.inputs["Coat Weight"].default_value = 1.0
principled.inputs["Coat Roughness"].default_value = 0.04
principled.inputs["Coat IOR"].default_value = 1.52

layer_weight = nodes.new(type="ShaderNodeLayerWeight")
layer_weight.location = (-350, 100)
layer_weight.inputs["Blend"].default_value = 0.35

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-80, 100)
color_ramp.color_ramp.interpolation = "B_SPLINE"

elements = color_ramp.color_ramp.elements
elements[0].position = 0.0
elements[0].color = (0.01, 0.35, 0.10, 1.0)

elements[1].position = 1.0
elements[1].color = (0.38, 0.02, 0.42, 1.0)

mid1 = elements.new(0.45)
mid1.color = (0.01, 0.28, 0.28, 1.0)

mid2 = elements.new(0.75)
mid2.color = (0.10, 0.05, 0.45, 1.0)

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-550, -200)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, -200)
noise.inputs["Scale"].default_value = 45.0
noise.inputs["Detail"].default_value = 4.0
noise.inputs["Roughness"].default_value = 0.5

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-80, -200)
bump.inputs["Strength"].default_value = 0.03
bump.inputs["Distance"].default_value = 0.01

links.new(layer_weight.outputs["Facing"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], principled.inputs["Base Color"])
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], principled.inputs["Normal"])
links.new(principled.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
