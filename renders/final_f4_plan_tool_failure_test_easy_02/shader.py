import bpy

mat = bpy.data.materials.new(name="MirrorChromeSteel")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-400, 0)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-200, 0)
noise.inputs["Scale"].default_value = 40.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.5

map_range = nodes.new(type="ShaderNodeMapRange")
map_range.location = (50, -100)
map_range.inputs["From Min"].default_value = 0.0
map_range.inputs["From Max"].default_value = 1.0
map_range.inputs["To Min"].default_value = 0.03
map_range.inputs["To Max"].default_value = 0.05

links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
