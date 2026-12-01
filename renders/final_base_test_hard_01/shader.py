import bpy

obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise ValueError("Object 'ShaderBall' not found")

mat = bpy.data.materials.new(name="OxidizedBrassPorthole")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# Ambient Occlusion for dark tarnished recesses
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-500, 300)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (-250, 300)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.75
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Mix Tarnished Recess Color and Warm Metallic Brass
brass_mix = nodes.new("ShaderNodeMix")
brass_mix.data_type = "RGBA"
brass_mix.location = (0, 300)
brass_mix.inputs[6].default_value = (0.045, 0.028, 0.015, 1.0)  # Dark tarnished recess
brass_mix.inputs[7].default_value = (0.68, 0.46, 0.16, 1.0)     # Warm metallic brass
links.new(ao_ramp.outputs["Color"], brass_mix.inputs[0])

# Noise for Turquoise Salt-Crust Spots
salt_noise = nodes.new("ShaderNodeTexNoise")
salt_noise.location = (-650, -50)
salt_noise.inputs["Scale"].default_value = 14.0
salt_noise.inputs["Detail"].default_value = 8.0
salt_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], salt_noise.inputs["Vector"])

salt_ramp = nodes.new("ShaderNodeValToRGB")
salt_ramp.location = (-350, -50)
salt_ramp.color_ramp.elements[0].position = 0.57
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.64
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(salt_noise.outputs["Fac"], salt_ramp.inputs["Fac"])

# Mix Brass/Tarnish with Turquoise Salt-Crust
final_color_mix = nodes.new("ShaderNodeMix")
final_color_mix.data_type = "RGBA"
final_color_mix.location = (250, 200)
final_color_mix.inputs[7].default_value = (0.14, 0.56, 0.52, 1.0)  # Turquoise salt-crust
links.new(salt_ramp.outputs["Color"], final_color_mix.inputs[0])
links.new(brass_mix.outputs[2], final_color_mix.inputs[6])
links.new(final_color_mix.outputs[2], bsdf.inputs["Base Color"])

# Metallic: 1.0 for brass, 0.0 for salt-crust
metallic_mix = nodes.new("ShaderNodeMix")
metallic_mix.data_type = "FLOAT"
metallic_mix.location = (250, 0)
metallic_mix.inputs[2].default_value = 0.95  # Brass metallic
metallic_mix.inputs[3].default_value = 0.0   # Salt-crust non-metallic
links.new(salt_ramp.outputs["Color"], metallic_mix.inputs[0])
links.new(metallic_mix.outputs[0], bsdf.inputs["Metallic"])

# Roughness: Tarnish is rougher than brass, salt-crust is very rough
brass_rough_mix = nodes.new("ShaderNodeMix")
brass_rough_mix.data_type = "FLOAT"
brass_rough_mix.location = (0, -200)
brass_rough_mix.inputs[2].default_value = 0.55  # Tarnish roughness
brass_rough_mix.inputs[3].default_value = 0.24  # Polished brass highlight roughness
links.new(ao_ramp.outputs["Color"], brass_rough_mix.inputs[0])

final_rough_mix = nodes.new("ShaderNodeMix")
final_rough_mix.data_type = "FLOAT"
final_rough_mix.location = (250, -200)
final_rough_mix.inputs[3].default_value = 0.9   # Salt-crust roughness
links.new(salt_ramp.outputs["Color"], final_rough_mix.inputs[0])
links.new(brass_rough_mix.outputs[0], final_rough_mix.inputs[2])
links.new(final_rough_mix.outputs[0], bsdf.inputs["Roughness"])

# Pitted Bump
pit_noise = nodes.new("ShaderNodeTexNoise")
pit_noise.location = (-650, -350)
pit_noise.inputs["Scale"].default_value = 45.0
pit_noise.inputs["Detail"].default_value = 10.0
pit_noise.inputs["Roughness"].default_value = 0.72
links.new(tex_coord.outputs["Object"], pit_noise.inputs["Vector"])

pit_ramp = nodes.new("ShaderNodeValToRGB")
pit_ramp.location = (-350, -350)
pit_ramp.color_ramp.elements[0].position = 0.35
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.52
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_noise.outputs["Fac"], pit_ramp.inputs["Fac"])

# Combine pitted surface with raised salt-crust
bump_mix = nodes.new("ShaderNodeMix")
bump_mix.data_type = "FLOAT"
bump_mix.location = (0, -400)
bump_mix.inputs[3].default_value = 1.0
links.new(salt_ramp.outputs["Color"], bump_mix.inputs[0])
links.new(pit_ramp.outputs["Color"], bump_mix.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (250, -400)
bump.inputs["Strength"].default_value = 0.28
bump.inputs["Distance"].default_value = 0.01
links.new(bump_mix.outputs[0], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
