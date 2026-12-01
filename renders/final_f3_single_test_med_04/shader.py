import bpy

# Ensure material exists
mat_name = "PumiceStone"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear existing nodes
nodes.clear()

# Create Output and Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["Metallic"].default_value = 0.0

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate and Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Macro Noise Texture for pale grey-beige base color variation
macro_noise = nodes.new(type="ShaderNodeTexNoise")
macro_noise.location = (-350, 250)
macro_noise.inputs["Scale"].default_value = 3.5
macro_noise.inputs["Detail"].default_value = 4.0
macro_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], macro_noise.inputs["Vector"])

color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-100, 250)
color_ramp.color_ramp.elements[0].position = 0.25
color_ramp.color_ramp.elements[0].color = (0.42, 0.40, 0.37, 1.0)
color_ramp.color_ramp.elements[1].position = 0.75
color_ramp.color_ramp.elements[1].color = (0.62, 0.59, 0.54, 1.0)
links.new(macro_noise.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Multi-detail Noise Texture for fine porous pits
pore_noise = nodes.new(type="ShaderNodeTexNoise")
pore_noise.location = (-350, -100)
pore_noise.inputs["Scale"].default_value = 25.0
pore_noise.inputs["Detail"].default_value = 12.0
pore_noise.inputs["Roughness"].default_value = 0.75
links.new(mapping.outputs["Vector"], pore_noise.inputs["Vector"])

# Roughness ColorRamp (0.75 - 0.98)
rough_ramp = nodes.new(type="ShaderNodeValToRGB")
rough_ramp.location = (-100, -50)
rough_ramp.color_ramp.elements[0].position = 0.2
rough_ramp.color_ramp.elements[0].color = (0.75, 0.75, 0.75, 1.0)
rough_ramp.color_ramp.elements[1].position = 0.8
rough_ramp.color_ramp.elements[1].color = (0.98, 0.98, 0.98, 1.0)
links.new(pore_noise.outputs["Fac"], rough_ramp.inputs["Fac"])
links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])

# Bump node for porous surface relief
bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -250)
bump.inputs["Strength"].default_value = 0.8
bump.inputs["Distance"].default_value = 0.02
links.new(pore_noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
