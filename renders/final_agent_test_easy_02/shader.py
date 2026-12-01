import bpy

# Create or replace material
mat_name = "MirrorChromeSteel"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True

nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Material Output
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Base Color"].default_value = (0.95, 0.955, 0.96, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Roughness"].default_value = 0.04

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate (Object)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, -100)

# Subtle procedural noise for roughness variation
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-350, -50)
noise_rough.inputs["Scale"].default_value = 25.0
noise_rough.inputs["Detail"].default_value = 4.0
noise_rough.inputs["Roughness"].default_value = 0.55

links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])

# Map Range for subtle roughness around 0.04 (0.03 to 0.045)
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-100, -50)
map_rough.inputs["From Min"].default_value = 0.3
map_rough.inputs["From Max"].default_value = 0.7
map_rough.inputs["To Min"].default_value = 0.03
map_rough.inputs["To Max"].default_value = 0.045

links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Minimal micro-bump
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-350, -300)
noise_bump.inputs["Scale"].default_value = 80.0
noise_bump.inputs["Detail"].default_value = 6.0
noise_bump.inputs["Roughness"].default_value = 0.5

links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -300)
bump.inputs["Strength"].default_value = 0.008
bump.inputs["Distance"].default_value = 0.001

links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
