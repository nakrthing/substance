import bpy

mat = bpy.data.materials.new(name="Matte_Chalky_Sage_Ceramic")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Roughness"].default_value = 0.88
bsdf.inputs["Specular IOR Level"].default_value = 0.35

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-350, 150)
noise_color.inputs["Scale"].default_value = 18.0
noise_color.inputs["Detail"].default_value = 6.0
noise_color.inputs["Roughness"].default_value = 0.65

ramp_color = nodes.new(type="ShaderNodeValToRGB")
ramp_color.location = (-100, 150)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.34, 0.44, 0.35, 1.0)
ramp_color.color_ramp.elements[1].position = 0.75
ramp_color.color_ramp.elements[1].color = (0.42, 0.52, 0.43, 1.0)

noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-350, -50)
noise_rough.inputs["Scale"].default_value = 35.0
noise_rough.inputs["Detail"].default_value = 4.0

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-100, -50)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.85
map_rough.inputs["To Max"].default_value = 0.91

noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-350, -250)
noise_bump.inputs["Scale"].default_value = 120.0
noise_bump.inputs["Detail"].default_value = 8.0
noise_bump.inputs["Roughness"].default_value = 0.7

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-100, -250)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.002

links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])
links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], bsdf.inputs["Base Color"])

links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
