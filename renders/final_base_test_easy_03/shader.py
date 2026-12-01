import bpy

mat = bpy.data.materials.new(name="AmberHoneyResin")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

principled = nodes.new(type="ShaderNodeBsdfPrincipled")
principled.location = (250, 0)
principled.inputs["IOR"].default_value = 1.53
principled.inputs["Transmission Weight"].default_value = 0.88
principled.inputs["Subsurface Weight"].default_value = 0.30
principled.inputs["Subsurface Scale"].default_value = 0.15
principled.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.10)
principled.inputs["Specular IOR Level"].default_value = 0.55
principled.inputs["Coat Weight"].default_value = 0.35
principled.inputs["Coat Roughness"].default_value = 0.02

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-350, 150)
noise_color.inputs["Scale"].default_value = 3.5
noise_color.inputs["Detail"].default_value = 4.0
noise_color.inputs["Roughness"].default_value = 0.55

ramp_color = nodes.new(type="ShaderNodeValToRGB")
ramp_color.location = (-100, 150)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.68, 0.22, 0.02, 1.0)
ramp_color.color_ramp.elements[1].position = 0.78
ramp_color.color_ramp.elements[1].color = (0.95, 0.48, 0.06, 1.0)

noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-350, -150)
noise_rough.inputs["Scale"].default_value = 12.0
noise_rough.inputs["Detail"].default_value = 2.0

ramp_rough = nodes.new(type="ShaderNodeValToRGB")
ramp_rough.location = (-100, -150)
ramp_rough.color_ramp.elements[0].position = 0.2
ramp_rough.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
ramp_rough.color_ramp.elements[1].position = 0.8
ramp_rough.color_ramp.elements[1].color = (0.09, 0.09, 0.09, 1.0)

links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])
links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], principled.inputs["Base Color"])

links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])
links.new(noise_rough.outputs["Fac"], ramp_rough.inputs["Fac"])
links.new(ramp_rough.outputs["Color"], principled.inputs["Roughness"])

links.new(principled.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
