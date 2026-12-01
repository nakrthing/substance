import bpy

mat = bpy.data.materials.new(name="VinylCheckerboard")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

nodes.clear()

output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["IOR"].default_value = 1.48
bsdf.inputs["Specular IOR Level"].default_value = 0.5
links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-400, 0)
mapping.inputs["Scale"].default_value = (4.0, 4.0, 4.0)
links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])

checker = nodes.new(type="ShaderNodeTexChecker")
checker.location = (-100, 200)
checker.inputs["Scale"].default_value = 2.0
checker.inputs["Color1"].default_value = (0.015, 0.015, 0.018, 1.0)
checker.inputs["Color2"].default_value = (0.75, 0.68, 0.52, 1.0)
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])
links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-150, -150)
noise.inputs["Scale"].default_value = 60.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

map_range = nodes.new(type="ShaderNodeMapRange")
map_range.location = (80, -100)
map_range.inputs["From Min"].default_value = 0.3
map_range.inputs["From Max"].default_value = 0.7
map_range.inputs["To Min"].default_value = 0.22
map_range.inputs["To Max"].default_value = 0.35
links.new(noise.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (80, -320)
bump.inputs["Strength"].default_value = 0.03
bump.inputs["Distance"].default_value = 0.002
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
