import bpy

# Create or reuse material
mat_name = "SatinAnodizedChampagneTitanium"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

principled = nodes.new(type="ShaderNodeBsdfPrincipled")
principled.location = (300, 0)
principled.inputs["Metallic"].default_value = 1.0
links.new(principled.outputs["BSDF"], output.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Fine grain noise for anodized micro-texture
noise_fine = nodes.new(type="ShaderNodeTexNoise")
noise_fine.location = (-350, -150)
noise_fine.inputs["Scale"].default_value = 180.0
noise_fine.inputs["Detail"].default_value = 8.0
noise_fine.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

# Broad subtle noise for champagne tint variation
noise_broad = nodes.new(type="ShaderNodeTexNoise")
noise_broad.location = (-350, 150)
noise_broad.inputs["Scale"].default_value = 12.0
noise_broad.inputs["Detail"].default_value = 4.0
noise_broad.inputs["Roughness"].default_value = 0.5
links.new(mapping.outputs["Vector"], noise_broad.inputs["Vector"])

# Base Color: pale warm silver-beige (champagne titanium) with subtle variation
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-80, 200)
color_ramp.color_ramp.elements[0].position = 0.3
color_ramp.color_ramp.elements[0].color = (0.74, 0.69, 0.61, 1.0)
color_ramp.color_ramp.elements[1].position = 0.7
color_ramp.color_ramp.elements[1].color = (0.82, 0.77, 0.69, 1.0)
links.new(noise_broad.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], principled.inputs["Base Color"])

# Roughness: ~0.28 (0.24 - 0.32)
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-80, -40)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.24
map_rough.inputs["To Max"].default_value = 0.32
links.new(noise_fine.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], principled.inputs["Roughness"])

# Subtle micro-bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (80, -240)
bump.inputs["Strength"].default_value = 0.03
bump.inputs["Distance"].default_value = 0.002
links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], principled.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
