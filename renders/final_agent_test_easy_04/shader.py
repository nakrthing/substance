import bpy

# Ensure material exists
mat = bpy.data.materials.new(name="CobaltBlueEnamel")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.015
bsdf.inputs["Coat IOR"].default_value = 1.5

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Subtle tonal variation in deep cobalt blue
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-500, 200)
noise_color.inputs["Scale"].default_value = 8.0
noise_color.inputs["Detail"].default_value = 4.0
noise_color.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])

ramp_color = nodes.new(type="ShaderNodeValToRGB")
ramp_color.location = (-200, 200)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.008, 0.032, 0.22, 1.0)  # Deep cobalt
ramp_color.color_ramp.elements[1].position = 0.75
ramp_color.color_ramp.elements[1].color = (0.014, 0.052, 0.30, 1.0)  # Slightly lighter cobalt
links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle micro-roughness variation on base enamel
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-500, -50)
noise_rough.inputs["Scale"].default_value = 35.0
noise_rough.inputs["Detail"].default_value = 5.0
noise_rough.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-200, -50)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.04
map_rough.inputs["To Max"].default_value = 0.12
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Very fine orange-peel / micro-bump
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-500, -300)
noise_bump.inputs["Scale"].default_value = 60.0
noise_bump.inputs["Detail"].default_value = 3.0
noise_bump.inputs["Roughness"].default_value = 0.5
links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -300)
bump.inputs["Strength"].default_value = 0.025
bump.inputs["Distance"].default_value = 0.002
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
