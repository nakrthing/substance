import bpy

# Ensure material exists or create new one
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
bsdf.inputs["Specular IOR Level"].default_value = 0.45

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates (Object space)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# Low-frequency Noise for broad color & roughness variation
noise_low = nodes.new(type="ShaderNodeTexNoise")
noise_low.location = (-600, 200)
noise_low.inputs["Scale"].default_value = 4.5
noise_low.inputs["Detail"].default_value = 3.0
noise_low.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise_low.inputs["Vector"])

# Fine-grain Noise for chalky micro-speckles and bump
noise_fine = nodes.new(type="ShaderNodeTexNoise")
noise_fine.location = (-600, -150)
noise_fine.inputs["Scale"].default_value = 85.0
noise_fine.inputs["Detail"].default_value = 8.0
noise_fine.inputs["Roughness"].default_value = 0.72
links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])

# Base Color: Sage-green variation
ramp_base = nodes.new(type="ShaderNodeValToRGB")
ramp_base.location = (-300, 280)
ramp_base.color_ramp.elements[0].position = 0.25
ramp_base.color_ramp.elements[0].color = (0.22, 0.31, 0.24, 1.0)
ramp_base.color_ramp.elements[1].position = 0.75
ramp_base.color_ramp.elements[1].color = (0.29, 0.39, 0.31, 1.0)
links.new(noise_low.outputs["Fac"], ramp_base.inputs["Fac"])

# Chalky micro-speckles mask
ramp_speckle = nodes.new(type="ShaderNodeValToRGB")
ramp_speckle.location = (-300, 40)
ramp_speckle.color_ramp.elements[0].position = 0.45
ramp_speckle.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_speckle.color_ramp.elements[1].position = 0.75
ramp_speckle.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_fine.outputs["Fac"], ramp_speckle.inputs["Fac"])

# Mix subtle chalky speckles into base color
mix_speckle = nodes.new(type="ShaderNodeMix")
mix_speckle.data_type = "RGBA"
mix_speckle.location = (-20, 200)
mix_speckle.inputs["B"].default_value = (0.42, 0.49, 0.42, 1.0)
links.new(ramp_speckle.outputs["Color"], mix_speckle.inputs["Factor"])
links.new(ramp_base.outputs["Color"], mix_speckle.inputs["A"])

# Subtle Ambient Occlusion for chalky depth
ao = nodes.new(type="ShaderNodeAmbientOcclusion")
ao.location = (-300, 460)
ao.samples = 8
ao.inputs["Distance"].default_value = 0.15
links.new(mix_speckle.outputs["Result"], ao.inputs["Color"])

mix_ao = nodes.new(type="ShaderNodeMix")
mix_ao.data_type = "RGBA"
mix_ao.blend_type = "MULTIPLY"
mix_ao.location = (130, 220)
mix_ao.inputs["Factor"].default_value = 0.18
links.new(mix_speckle.outputs["Result"], mix_ao.inputs["A"])
links.new(ao.outputs["AO"], mix_ao.inputs["B"])

links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness: centered around 0.88 (0.84 - 0.93)
mix_rough_noise = nodes.new(type="ShaderNodeMix")
mix_rough_noise.data_type = "FLOAT"
mix_rough_noise.location = (-300, -180)
mix_rough_noise.inputs["Factor"].default_value = 0.4
links.new(noise_low.outputs["Fac"], mix_rough_noise.inputs["A"])
links.new(noise_fine.outputs["Fac"], mix_rough_noise.inputs["B"])

map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-50, -180)
map_rough.inputs["From Min"].default_value = 0.2
map_rough.inputs["From Max"].default_value = 0.8
map_rough.inputs["To Min"].default_value = 0.84
map_rough.inputs["To Max"].default_value = 0.93
links.new(mix_rough_noise.outputs["Result"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Bump: subtle fine-grain matte ceramic texture
bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -350)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.005
links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
