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
bsdf.inputs["IOR"].default_value = 1.49
bsdf.inputs["Specular IOR Level"].default_value = 0.5
bsdf.inputs["Coat Weight"].default_value = 0.15
bsdf.inputs["Coat Roughness"].default_value = 0.15

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-400, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)

checker = nodes.new(type="ShaderNodeTexChecker")
checker.location = (-100, 200)
checker.inputs["Scale"].default_value = 8.0
checker.inputs["Color1"].default_value = (0.85, 0.80, 0.70, 1.0)
checker.inputs["Color2"].default_value = (0.03, 0.03, 0.035, 1.0)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-200, -150)
noise.inputs["Scale"].default_value = 35.0
noise.inputs["Detail"].default_value = 4.0
noise.inputs["Roughness"].default_value = 0.6

roughness_range = nodes.new(type="ShaderNodeMapRange")
roughness_range.location = (50, -100)
roughness_range.inputs["From Min"].default_value = 0.2
roughness_range.inputs["From Max"].default_value = 0.8
roughness_range.inputs["To Min"].default_value = 0.22
roughness_range.inputs["To Max"].default_value = 0.36

bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -320)
bump.inputs["Strength"].default_value = 0.02
bump.inputs["Distance"].default_value = 0.005

links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])
links.new(noise.outputs["Fac"], roughness_range.inputs["Value"])
links.new(roughness_range.outputs["Result"], bsdf.inputs["Roughness"])

links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
