import bpy

mat = bpy.data.materials.new(name="GlacierIce")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
bsdf.inputs["IOR"].default_value = 1.31
bsdf.inputs["Transmission Weight"].default_value = 0.75
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (-550, 150)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 7.5
voronoi.inputs["Randomness"].default_value = 1.0
links.new(tex_coord.outputs["Object"], voronoi.inputs["Vector"])

fracture_ramp = nodes.new(type="ShaderNodeValToRGB")
fracture_ramp.location = (-300, 150)
fracture_ramp.color_ramp.elements[0].position = 0.0
fracture_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
fracture_ramp.color_ramp.elements[1].position = 0.045
fracture_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], fracture_ramp.inputs["Fac"])

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-550, -150)
noise.inputs["Scale"].default_value = 10.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

ice_color_ramp = nodes.new(type="ShaderNodeValToRGB")
ice_color_ramp.location = (-300, -100)
ice_color_ramp.color_ramp.elements[0].position = 0.25
ice_color_ramp.color_ramp.elements[0].color = (0.12, 0.42, 0.72, 1.0)
ice_color_ramp.color_ramp.elements[1].position = 0.75
ice_color_ramp.color_ramp.elements[1].color = (0.62, 0.86, 0.98, 1.0)
links.new(noise.outputs["Fac"], ice_color_ramp.inputs["Fac"])

mix_color = nodes.new(type="ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (50, 100)
mix_color.inputs[7].default_value = (0.95, 0.98, 1.0, 1.0)
links.new(fracture_ramp.outputs["Color"], mix_color.inputs["Factor"])
links.new(ice_color_ramp.outputs["Color"], mix_color.inputs[6])
links.new(mix_color.outputs[2], bsdf.inputs["Base Color"])

roughness_ramp = nodes.new(type="ShaderNodeValToRGB")
roughness_ramp.location = (-100, -220)
roughness_ramp.color_ramp.elements[0].position = 0.3
roughness_ramp.color_ramp.elements[0].color = (0.05, 0.05, 0.05, 1.0)
roughness_ramp.color_ramp.elements[1].position = 0.75
roughness_ramp.color_ramp.elements[1].color = (0.32, 0.32, 0.32, 1.0)
links.new(noise.outputs["Fac"], roughness_ramp.inputs["Fac"])
links.new(roughness_ramp.outputs["Color"], bsdf.inputs["Roughness"])

bump_mix = nodes.new(type="ShaderNodeMix")
bump_mix.data_type = "FLOAT"
bump_mix.location = (50, -350)
bump_mix.inputs["Factor"].default_value = 0.35
links.new(fracture_ramp.outputs["Color"], bump_mix.inputs[2])
links.new(noise.outputs["Fac"], bump_mix.inputs[3])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (280, -300)
bump.inputs["Strength"].default_value = 0.25
bump.inputs["Distance"].default_value = 0.02
links.new(bump_mix.outputs[0], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
