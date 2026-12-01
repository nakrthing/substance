import bpy

mat = bpy.data.materials.new(name="ZebraWood")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 0.25)

noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-600, -220)
noise.inputs["Scale"].default_value = 3.5
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6

mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-400, 0)
mix_vec.inputs["Factor"].default_value = 0.15

wave = nodes.new("ShaderNodeTexWave")
wave.location = (-200, 0)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 6.0
wave.inputs["Distortion"].default_value = 4.5
wave.inputs["Detail"].default_value = 4.0
wave.inputs["Detail Scale"].default_value = 2.0
wave.inputs["Detail Roughness"].default_value = 0.5

ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (50, 100)
cr = ramp.color_ramp
cr.elements[0].position = 0.15
cr.elements[0].color = (0.07, 0.025, 0.01, 1.0)
cr.elements[1].position = 0.45
cr.elements[1].color = (0.48, 0.26, 0.10, 1.0)
e2 = cr.elements.new(0.70)
e2.color = (0.55, 0.31, 0.12, 1.0)
e3 = cr.elements.new(0.88)
e3.color = (0.08, 0.03, 0.01, 1.0)

bump = nodes.new("ShaderNodeBump")
bump.location = (50, -180)
bump.inputs["Strength"].default_value = 0.12
bump.inputs["Distance"].default_value = 0.01

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (350, 0)
bsdf.inputs["Roughness"].default_value = 0.35

output = nodes.new("ShaderNodeOutputMaterial")
output.location = (650, 0)

links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise.outputs["Color"], mix_vec.inputs["B"])
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])
links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
