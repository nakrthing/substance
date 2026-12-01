import bpy

# Create or get material
mat_name = "OxidizedBrassPorthole"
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
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# Ambient Occlusion for dark tarnished recesses
ao = nodes.new(type="ShaderNodeAmbientOcclusion")
ao.location = (-600, 350)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new(type="ShaderNodeValToRGB")
ao_ramp.location = (-350, 350)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.80
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Mix dark tarnished recess color with warm metallic brass
brass_mix = nodes.new(type="ShaderNodeMix")
brass_mix.data_type = "RGBA"
brass_mix.location = (-50, 350)
brass_mix.inputs["A"].default_value = (0.08, 0.05, 0.025, 1.0)  # Dark tarnished recess
brass_mix.inputs["B"].default_value = (0.76, 0.52, 0.18, 1.0)   # Warm metallic brass
links.new(ao_ramp.outputs["Color"], brass_mix.inputs["Factor"])

# Turquoise salt-crust spots via Noise and Color Ramp
salt_noise = nodes.new(type="ShaderNodeTexNoise")
salt_noise.location = (-600, 50)
salt_noise.inputs["Scale"].default_value = 9.0
salt_noise.inputs["Detail"].default_value = 8.0
salt_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], salt_noise.inputs["Vector"])

salt_ramp = nodes.new(type="ShaderNodeValToRGB")
salt_ramp.location = (-350, 50)
salt_ramp.color_ramp.elements[0].position = 0.57
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.66
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(salt_noise.outputs["Fac"], salt_ramp.inputs["Fac"])

# Mix brass/tarnish with turquoise salt-crust
final_color_mix = nodes.new(type="ShaderNodeMix")
final_color_mix.data_type = "RGBA"
final_color_mix.location = (250, 250)
final_color_mix.inputs["B"].default_value = (0.12, 0.60, 0.54, 1.0)  # Turquoise salt-crust
links.new(salt_ramp.outputs["Color"], final_color_mix.inputs["Factor"])
links.new(brass_mix.outputs["Result"], final_color_mix.inputs["A"])
links.new(final_color_mix.outputs["Result"], bsdf.inputs["Base Color"])

# Metallic: 1.0 for brass/tarnish, 0.0 for salt-crust
metallic_mix = nodes.new(type="ShaderNodeMix")
metallic_mix.data_type = "FLOAT"
metallic_mix.location = (250, 50)
metallic_mix.inputs["A"].default_value = 1.0
metallic_mix.inputs["B"].default_value = 0.0
links.new(salt_ramp.outputs["Color"], metallic_mix.inputs["Factor"])
links.new(metallic_mix.outputs["Result"], bsdf.inputs["Metallic"])

# Roughness: 0.55 in tarnished recesses, 0.22 on brass highlights, 0.88 on salt-crust
brass_rough_mix = nodes.new(type="ShaderNodeMix")
brass_rough_mix.data_type = "FLOAT"
brass_rough_mix.location = (-50, -100)
brass_rough_mix.inputs["A"].default_value = 0.55
brass_rough_mix.inputs["B"].default_value = 0.22
links.new(ao_ramp.outputs["Color"], brass_rough_mix.inputs["Factor"])

final_rough_mix = nodes.new(type="ShaderNodeMix")
final_rough_mix.data_type = "FLOAT"
final_rough_mix.location = (250, -100)
final_rough_mix.inputs["B"].default_value = 0.88
links.new(salt_ramp.outputs["Color"], final_rough_mix.inputs["Factor"])
links.new(brass_rough_mix.outputs["Result"], final_rough_mix.inputs["A"])
links.new(final_rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

# Pitted Bump
pit_noise = nodes.new(type="ShaderNodeTexNoise")
pit_noise.location = (-600, -300)
pit_noise.inputs["Scale"].default_value = 42.0
pit_noise.inputs["Detail"].default_value = 10.0
pit_noise.inputs["Roughness"].default_value = 0.72
links.new(tex_coord.outputs["Object"], pit_noise.inputs["Vector"])

pit_ramp = nodes.new(type="ShaderNodeValToRGB")
pit_ramp.location = (-350, -300)
pit_ramp.color_ramp.elements[0].position = 0.42
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.54
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_noise.outputs["Fac"], pit_ramp.inputs["Fac"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (250, -300)
bump.inputs["Strength"].default_value = 0.35
bump.inputs["Distance"].default_value = 0.02
links.new(pit_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
