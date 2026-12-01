import bpy

# Get or create material
mat_name = "MatteChalkySageCeramic"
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
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.35
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Subtle macro/meso noise for chalky color and roughness variation
noise_var = nodes.new(type="ShaderNodeTexNoise")
noise_var.location = (-550, 150)
noise_var.inputs["Scale"].default_value = 12.0
noise_var.inputs["Detail"].default_value = 6.0
noise_var.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_var.inputs["Vector"])

# Sage-green color variation
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-250, 250)
color_ramp.color_ramp.elements[0].position = 0.25
color_ramp.color_ramp.elements[0].color = (0.34, 0.43, 0.35, 1.0)
color_ramp.color_ramp.elements[1].position = 0.75
color_ramp.color_ramp.elements[1].color = (0.42, 0.50, 0.43, 1.0)
links.new(noise_var.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# High non-uniform roughness (~0.88, range 0.84 - 0.92)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-250, 0)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.84
rough_map.inputs["To Max"].default_value = 0.92
links.new(noise_var.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Fine-grain chalky micro-bump
noise_bump = nodes.new(type="ShaderNodeTexNoise")
noise_bump.location = (-550, -200)
noise_bump.inputs["Scale"].default_value = 140.0
noise_bump.inputs["Detail"].default_value = 8.0
noise_bump.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_bump.inputs["Vector"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (-250, -200)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.002
links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
