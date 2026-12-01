import bpy

mat = bpy.data.materials.new(name="MatteChalkySageCeramic")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.35

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-350, 200)
noise_color.inputs["Scale"].default_value = 18.0
noise_color.inputs["Detail"].default_value = 6.0
noise_color.inputs["Roughness"].default_value = 0.65

ramp_color = nodes.new(type="ShaderNodeValToRGB")
ramp_color.location = (-80, 200)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.23, 0.32, 0.21, 1.0)
ramp_color.color_ramp.elements[1].position = 0.75
ramp_color.color_ramp.elements[1].color = (0.31, 0.41, 0.28, 1.0)

noise_micro = nodes.new(type="ShaderNodeTexNoise")
noise_micro.location = (-350, -100)
noise_micro.inputs["Scale"].default_value = 140.0
noise_micro.inputs["Detail"].default_value = 8.0
noise_micro.inputs["Roughness"].default_value = 0.7

ramp_rough = nodes.new(type="ShaderNodeValToRGB")
ramp_rough.location = (-80, -40)
ramp_rough.color_ramp.elements[0].position = 0.2
ramp_rough.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
ramp_rough.color_ramp.elements[1].position = 0.8
ramp_rough.color_ramp.elements[1].color = (0.91, 0.91, 0.91, 1.0)

bump = nodes.new(type="ShaderNodeBump")
bump.location = (80, -220)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.005

links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])
links.new(tex_coord.outputs["Object"], noise_micro.inputs["Vector"])

links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], bsdf.inputs["Base Color"])

links.new(noise_micro.outputs["Fac"], ramp_rough.inputs["Fac"])
links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])

links.new(noise_micro.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
