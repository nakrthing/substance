import bpy

# Create or replace material
mat_name = "Matte_Chalky_Sage_Ceramic"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output node
output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.38
links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

# Texture Coordinate (Object space for seamless 3D ceramic)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# 1. Subtle chalky sage-green mottling (Base Color)
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-450, 220)
noise_color.inputs["Scale"].default_value = 6.5
noise_color.inputs["Detail"].default_value = 8.0
noise_color.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-180, 220)
# Muted sage-green palette
elem0 = color_ramp.color_ramp.elements[0]
elem0.position = 0.25
elem0.color = (0.31, 0.39, 0.33, 1.0)  # Slightly deeper sage

elem1 = color_ramp.color_ramp.elements[1]
elem1.position = 0.78
elem1.color = (0.44, 0.52, 0.45, 1.0)  # Soft chalky sage

links.new(noise_color.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# 2. High non-uniform roughness (~0.85 - 0.92, centered around 0.88)
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-450, -40)
noise_rough.inputs["Scale"].default_value = 28.0
noise_rough.inputs["Detail"].default_value = 6.0
noise_rough.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-180, -40)
map_rough.inputs["From Min"].default_value = 0.2
map_rough.inputs["From Max"].default_value = 0.8
map_rough.inputs["To Min"].default_value = 0.85
map_rough.inputs["To Max"].default_value = 0.92
map_rough.clamp = True
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# 3. Fine-grain micro-bump for matte ceramic texture
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-450, -280)
noise_bump.inputs["Scale"].default_value = 95.0
noise_bump.inputs["Detail"].default_value = 10.0
noise_bump.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-180, -280)
bump.inputs["Strength"].default_value = 0.045
bump.inputs["Distance"].default_value = 0.005
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
