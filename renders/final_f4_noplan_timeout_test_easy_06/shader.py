import bpy

# Create or replace material
mat_name = "Satin_Anodized_Champagne_Titanium"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output node
output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (400, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (100, 0)
bsdf.inputs["Base Color"].default_value = (0.78, 0.72, 0.63, 1.0)  # Pale warm silver-beige
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Roughness"].default_value = 0.28

# Subtle satin anodized micro-grain for roughness
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, -150)

noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-400, -150)
noise.inputs["Scale"].default_value = 180.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6

map_range = nodes.new(type="ShaderNodeMapRange")
map_range.location = (-180, -150)
map_range.inputs["From Min"].default_value = 0.0
map_range.inputs["From Max"].default_value = 1.0
map_range.inputs["To Min"].default_value = 0.25
map_range.inputs["To Max"].default_value = 0.31

# Very subtle micro-bump for anodized surface texture
bump = nodes.new(type="ShaderNodeBump")
bump.location = (-180, -350)
bump.inputs["Strength"].default_value = 0.015
bump.inputs["Distance"].default_value = 0.001

# Connect nodes
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])

links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
