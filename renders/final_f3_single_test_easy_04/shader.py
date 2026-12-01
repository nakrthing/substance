import bpy

# Get or create material
mat_name = "CobaltEnamel"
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
bsdf.location = (250, 0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.02
bsdf.inputs["Coat IOR"].default_value = 1.5

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

# Subtle Noise Texture for tonal & roughness variation
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, 0)
noise.inputs["Scale"].default_value = 18.0
noise.inputs["Detail"].default_value = 4.0
noise.inputs["Roughness"].default_value = 0.5
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

# Color Ramp for deep cobalt blue variation
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-80, 150)
color_ramp.color_ramp.elements[0].position = 0.25
color_ramp.color_ramp.elements[0].color = (0.008, 0.032, 0.24, 1.0)  # Deep cobalt
color_ramp.color_ramp.elements[1].position = 0.75
color_ramp.color_ramp.elements[1].color = (0.015, 0.055, 0.35, 1.0)  # Slightly brighter cobalt
links.new(noise.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Map Range for subtle base roughness variation
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-80, -80)
rough_map.inputs["From Min"].default_value = 0.2
rough_map.inputs["From Max"].default_value = 0.8
rough_map.inputs["To Min"].default_value = 0.12
rough_map.inputs["To Max"].default_value = 0.18
links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Subtle micro-bump for the enamel base
bump = nodes.new(type="ShaderNodeBump")
bump.location = (-80, -280)
bump.inputs["Strength"].default_value = 0.02
bump.inputs["Distance"].default_value = 0.005
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
