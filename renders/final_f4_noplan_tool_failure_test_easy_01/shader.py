import bpy

# Ensure material exists or create a new one
mat = bpy.data.materials.new(name="MatteChalkySageCeramic")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear default nodes
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
bsdf.inputs["IOR"].default_value = 1.5
if "Specular IOR Level" in bsdf.inputs:
    bsdf.inputs["Specular IOR Level"].default_value = 0.35

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Large-scale subtle color variation (chalky ceramic)
noise_color = nodes.new(type="ShaderNodeTexNoise")
noise_color.location = (-500, 200)
noise_color.inputs["Scale"].default_value = 12.0
noise_color.inputs["Detail"].default_value = 6.0
noise_color.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])

ramp_color = nodes.new(type="ShaderNodeValToRGB")
ramp_color.location = (-200, 200)
ramp_color.color_ramp.elements[0].position = 0.25
ramp_color.color_ramp.elements[0].color = (0.11, 0.17, 0.12, 1.0)  # Deeper sage
ramp_color.color_ramp.elements[1].position = 0.75
ramp_color.color_ramp.elements[1].color = (0.16, 0.23, 0.17, 1.0)  # Lighter chalky sage
links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])
links.new(ramp_color.outputs["Color"], bsdf.inputs["Base Color"])

# Fine-scale chalky grain for roughness and bump
noise_fine = nodes.new(type="ShaderNodeTexNoise")
noise_fine.location = (-500, -150)
noise_fine.inputs["Scale"].default_value = 180.0
noise_fine.inputs["Detail"].default_value = 8.0
noise_fine.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])

# Roughness variation around 0.88
ramp_rough = nodes.new(type="ShaderNodeValToRGB")
ramp_rough.location = (-200, -50)
ramp_rough.color_ramp.elements[0].position = 0.2
ramp_rough.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
ramp_rough.color_ramp.elements[1].position = 0.8
ramp_rough.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)
links.new(noise_fine.outputs["Fac"], ramp_rough.inputs["Fac"])
links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])

# Subtle chalky micro-bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -250)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.005
links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
