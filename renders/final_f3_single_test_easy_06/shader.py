import bpy

# Create or reuse material
mat_name = "Satin_Champagne_Titanium"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Base Color"].default_value = (0.76, 0.70, 0.62, 1.0)  # Pale warm silver-beige
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Roughness"].default_value = 0.28
bsdf.inputs["Anisotropic"].default_value = 0.25

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping (stretched for subtle satin brushed grain)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-500, 0)
mapping.inputs["Scale"].default_value = (12.0, 120.0, 12.0)

links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Fine directional Noise Texture for satin micro-grain
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-250, 0)
noise.inputs["Scale"].default_value = 45.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.55

links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Map noise to subtle roughness variation around 0.28 (0.24 - 0.32)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (0, 100)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.24
rough_map.inputs["To Max"].default_value = 0.32

links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle micro-grain bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -180)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.002

links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
