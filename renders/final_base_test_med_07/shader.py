import bpy

mat = bpy.data.materials.new(name="ConcentricMachinedSteel")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new("ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Anisotropic"].default_value = 0.85
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-500, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

wave = nodes.new("ShaderNodeTexWave")
wave.location = (-300, 0)
wave.wave_type = "RINGS"
wave.rings_direction = "Z"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 40.0
wave.inputs["Distortion"].default_value = 1.2
wave.inputs["Detail"].default_value = 6.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

color_ramp = nodes.new("ShaderNodeValToRGB")
color_ramp.location = (-50, 220)
color_ramp.color_ramp.elements[0].position = 0.0
color_ramp.color_ramp.elements[0].color = (0.58, 0.60, 0.63, 1.0)
color_ramp.color_ramp.elements[1].position = 1.0
color_ramp.color_ramp.elements[1].color = (0.70, 0.72, 0.75, 1.0)
links.new(wave.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (-50, 0)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.16
map_rough.inputs["To Max"].default_value = 0.34
links.new(wave.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

bump = nodes.new("ShaderNodeBump")
bump.location = (-50, -220)
bump.inputs["Strength"].default_value = 0.05
bump.inputs["Distance"].default_value = 0.002
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

tangent = nodes.new("ShaderNodeTangent")
tangent.location = (-50, -400)
tangent.direction_type = "RADIAL"
tangent.axis = "Z"
links.new(tangent.outputs["Tangent"], bsdf.inputs["Tangent"])

obj = bpy.data.objects.get("ShaderBall")
if obj is not None and obj.data is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
