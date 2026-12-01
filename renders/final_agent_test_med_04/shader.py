import bpy

# Get or create material
mat_name = "PumiceStone"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Specular IOR Level"].default_value = 0.25
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Base Color: desaturated light grey-beige with mineral variation
noise_color = nodes.new("ShaderNodeTexNoise")
noise_color.location = (-450, 320)
noise_color.inputs["Scale"].default_value = 8.0
noise_color.inputs["Detail"].default_value = 10.0
noise_color.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], noise_color.inputs["Vector"])

ramp_color = nodes.new("ShaderNodeValToRGB")
ramp_color.location = (-200, 320)
cr_c = ramp_color.color_ramp
cr_c.elements[0].position = 0.25
cr_c.elements[0].color = (0.34, 0.32, 0.29, 1.0)
cr_c.elements[1].position = 0.75
cr_c.elements[1].color = (0.58, 0.55, 0.50, 1.0)
links.new(noise_color.outputs["Fac"], ramp_color.inputs["Fac"])

# 2. Roughness: high matte variation (0.85 - 0.98)
noise_rough = nodes.new("ShaderNodeTexNoise")
noise_rough.location = (-450, 60)
noise_rough.inputs["Scale"].default_value = 16.0
noise_rough.inputs["Detail"].default_value = 8.0
noise_rough.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_rough.inputs["Vector"])

ramp_rough = nodes.new("ShaderNodeValToRGB")
ramp_rough.location = (-200, 60)
cr_r = ramp_rough.color_ramp
cr_r.elements[0].position = 0.2
cr_r.elements[0].color = (0.85, 0.85, 0.85, 1.0)
cr_r.elements[1].position = 0.8
cr_r.elements[1].color = (0.98, 0.98, 0.98, 1.0)
links.new(noise_rough.outputs["Fac"], ramp_rough.inputs["Fac"])
links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])

# 3. Bump: multi-detail Noise Texture for deep, sharp porous pumice pitting
noise_pores = nodes.new("ShaderNodeTexNoise")
noise_pores.location = (-450, -240)
noise_pores.inputs["Scale"].default_value = 22.0
noise_pores.inputs["Detail"].default_value = 15.0
noise_pores.inputs["Roughness"].default_value = 0.9
links.new(mapping.outputs["Vector"], noise_pores.inputs["Vector"])

ramp_pores = nodes.new("ShaderNodeValToRGB")
ramp_pores.location = (-200, -240)
cr_p = ramp_pores.color_ramp
cr_p.elements[0].position = 0.42
cr_p.elements[0].color = (0.0, 0.0, 0.0, 1.0)
cr_p.elements[1].position = 0.56
cr_p.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(noise_pores.outputs["Fac"], ramp_pores.inputs["Fac"])

# Darken inside the deep pores for extra visual depth
mix_ao = nodes.new("ShaderNodeMix")
mix_ao.data_type = "RGBA"
mix_ao.blend_type = "MULTIPLY"
mix_ao.location = (180, 260)
mix_ao.inputs["Factor"].default_value = 0.45
links.new(ramp_color.outputs["Color"], mix_ao.inputs[6])
links.new(ramp_pores.outputs["Color"], mix_ao.inputs[7])
links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

bump = nodes.new("ShaderNodeBump")
bump.location = (220, -240)
bump.inputs["Strength"].default_value = 1.0
bump.inputs["Distance"].default_value = 0.06
links.new(ramp_pores.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
