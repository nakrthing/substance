import bpy

mat = bpy.data.materials.new(name="Checkerboard_Vinyl_Tiles")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["IOR"].default_value = 1.48
bsdf.inputs["Specular IOR Level"].default_value = 0.5

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-400, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)

checker = nodes.new(type="ShaderNodeTexChecker")
checker.location = (-100, 200)
checker.inputs["Color1"].default_value = (0.85, 0.80, 0.68, 1.0)
checker.inputs["Color2"].default_value = (0.02, 0.02, 0.025, 1.0)
checker.inputs["Scale"].default_value = 5.0

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-100, -100)
noise.inputs["Scale"].default_value = 30.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6

map_range = nodes.new(type="ShaderNodeMapRange")
map_range.location = (100, -50)
map_range.inputs["From Min"].default_value = 0.2
map_range.inputs["From Max"].default_value = 0.8
map_range.inputs["To Min"].default_value = 0.18
map_range.inputs["To Max"].default_value = 0.32

bump = nodes.new(type="ShaderNodeBump")
bump.location = (100, -250)
bump.inputs["Strength"].default_value = 0.02
bump.inputs["Distance"].default_value = 0.01

links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])
links.new(noise.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
