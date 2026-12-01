import bpy

# Create or reuse material
mat_name = "Matte_Sage_Ceramic"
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
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.52
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates (Object)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# 1. Low-frequency Noise for subtle sage-green tonal variation
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-500, 250)
noise_color.inputs["Scale"].default_value = 3.5
noise_color.inputs["Detail"].default_value = 4.0
noise_color.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-200, 250)
# Subtle chalky sage-green palette
c1 = color_ramp.color_ramp.elements[0]
c1.position = 0.25
c1.color = (0.31, 0.39, 0.31, 1.0)  # Slightly deeper sage
c2 = color_ramp.color_ramp.elements[1]
c2.position = 0.75
c2.color = (0.40, 0.48, 0.39, 1.0)  # Soft chalky sage
links.new(noise_color.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# 2. High non-uniform Roughness (~0.84 - 0.92, centered around 0.88)
noise_rough = nodes.new(type="ShaderNodeTexNoise")
noise_rough.location = (-500, 0)
noise_rough.inputs["Scale"].default_value = 12.0
noise_rough.inputs["Detail"].default_value = 6.0
noise_rough.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-200, 0)
map_rough.inputs["From Min"].default_value = 0.25
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.84
map_rough.inputs["To Max"].default_value = 0.92
links.new(noise_rough.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# 3. Fine-grain micro-Bump for chalky ceramic surface
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-500, -250)
noise_bump.inputs["Scale"].default_value = 120.0
noise_bump.inputs["Detail"].default_value = 8.0
noise_bump.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (0, -250)
bump.inputs["Strength"].default_value = 0.08
bump.inputs["Distance"].default_value = 0.002
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
