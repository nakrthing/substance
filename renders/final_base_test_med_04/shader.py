import bpy

mat = bpy.data.materials.new(name="Pumice_Stone")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

noise_macro = nodes.new(type="ShaderNodeTexNoise")
noise_macro.location = (-350, 200)
noise_macro.inputs["Scale"].default_value = 8.0
noise_macro.inputs["Detail"].default_value = 12.0
noise_macro.inputs["Roughness"].default_value = 0.75
links.new(mapping.outputs["Vector"], noise_macro.inputs["Vector"])

noise_micro = nodes.new(type="ShaderNodeTexNoise")
noise_micro.location = (-350, -100)
noise_micro.inputs["Scale"].default_value = 45.0
noise_micro.inputs["Detail"].default_value = 15.0
noise_micro.inputs["Roughness"].default_value = 0.85
links.new(mapping.outputs["Vector"], noise_micro.inputs["Vector"])

mix_height = nodes.new(type="ShaderNodeMix")
mix_height.data_type = "FLOAT"
mix_height.location = (-120, -50)
mix_height.inputs["Factor"].default_value = 0.45
links.new(noise_macro.outputs["Fac"], mix_height.inputs["A"])
links.new(noise_micro.outputs["Fac"], mix_height.inputs["B"])

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (20, 250)
color_ramp.color_ramp.elements[0].position = 0.28
color_ramp.color_ramp.elements[0].color = (0.18, 0.17, 0.16, 1.0)
elem_mid = color_ramp.color_ramp.elements.new(0.55)
elem_mid.color = (0.45, 0.43, 0.41, 1.0)
color_ramp.color_ramp.elements[2].position = 0.82
color_ramp.color_ramp.elements[2].color = (0.62, 0.60, 0.57, 1.0)
links.new(mix_height.outputs["Result"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

roughness_ramp = nodes.new(type="ShaderNodeValToRGB")
roughness_ramp.location = (20, 20)
roughness_ramp.color_ramp.elements[0].position = 0.2
roughness_ramp.color_ramp.elements[0].color = (0.76, 0.76, 0.76, 1.0)
roughness_ramp.color_ramp.elements[1].position = 0.8
roughness_ramp.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1.0)
links.new(noise_macro.outputs["Fac"], roughness_ramp.inputs["Fac"])
links.new(roughness_ramp.outputs["Color"], bsdf.inputs["Roughness"])

pore_ramp = nodes.new(type="ShaderNodeValToRGB")
pore_ramp.location = (-120, -280)
pore_ramp.color_ramp.elements[0].position = 0.35
pore_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pore_ramp.color_ramp.elements[1].position = 0.72
pore_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(mix_height.outputs["Result"], pore_ramp.inputs["Fac"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (120, -220)
bump.inputs["Strength"].default_value = 0.65
bump.inputs["Distance"].default_value = 0.02
links.new(pore_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
