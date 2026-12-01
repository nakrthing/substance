import bpy

# Create or get material
mat_name = "MatteChalkySageCeramic"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output node
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.25

# Texture Coordinate
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Fine chalky noise for color & roughness variation
noise_fine = nodes.new(type="ShaderNodeTexNoise")
noise_fine.location = (-550, 150)
noise_fine.inputs["Scale"].default_value = 45.0
noise_fine.inputs["Detail"].default_value = 8.0
noise_fine.inputs["Roughness"].default_value = 0.65

# Subtle macro variation
noise_macro = nodes.new(type="ShaderNodeTexNoise")
noise_macro.location = (-550, -150)
noise_macro.inputs["Scale"].default_value = 6.0
noise_macro.inputs["Detail"].default_value = 3.0
noise_macro.inputs["Roughness"].default_value = 0.5

# Color Ramp for sage-green chalky variation
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-250, 200)
color_ramp.color_ramp.elements[0].position = 0.25
color_ramp.color_ramp.elements[0].color = (0.36, 0.44, 0.35, 1.0)  # deeper sage
color_ramp.color_ramp.elements[1].position = 0.75
color_ramp.color_ramp.elements[1].color = (0.48, 0.56, 0.45, 1.0)  # lighter chalky sage

# Map Range for Roughness (~0.88)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-250, -50)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.85
rough_map.inputs["To Max"].default_value = 0.92

# Subtle Bump for chalky ceramic feel
bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -250)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.002

# Links
links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])
links.new(tex_coord.outputs["Object"], noise_macro.inputs["Vector"])

links.new(noise_macro.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

links.new(noise_fine.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
