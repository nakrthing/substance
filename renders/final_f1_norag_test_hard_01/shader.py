import bpy

# Get or create material
mat_name = "Oxidized_Brass_Porthole"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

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

# Texture Coordinates (Object)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

# Ambient Occlusion for dark tarnished recesses
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-600, 350)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (-350, 350)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.72
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Brass vs Tarnish Color Mix
brass_tarnish_mix = nodes.new("ShaderNodeMix")
brass_tarnish_mix.data_type = 'RGBA'
brass_tarnish_mix.location = (-100, 350)
brass_tarnish_mix.inputs[6].default_value = (0.10, 0.07, 0.03, 1.0)  # Dark tarnished recess
brass_tarnish_mix.inputs[7].default_value = (0.80, 0.56, 0.22, 1.0)  # Warm metallic brass
links.new(ao_ramp.outputs["Color"], brass_tarnish_mix.inputs["Factor"])

# Noise + ColorRamp for Turquoise Salt-Crust Spots
salt_noise = nodes.new("ShaderNodeTexNoise")
salt_noise.location = (-600, 50)
salt_noise.inputs["Scale"].default_value = 11.0
salt_noise.inputs["Detail"].default_value = 10.0
salt_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], salt_noise.inputs["Vector"])

salt_ramp = nodes.new("ShaderNodeValToRGB")
salt_ramp.location = (-350, 50)
salt_ramp.color_ramp.elements[0].position = 0.58
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.66
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(salt_noise.outputs["Fac"], salt_ramp.inputs["Fac"])

# Mix Brass/Tarnish with Turquoise Salt-Crust
final_color_mix = nodes.new("ShaderNodeMix")
final_color_mix.data_type = 'RGBA'
final_color_mix.location = (250, 250)
final_color_mix.inputs[7].default_value = (0.16, 0.62, 0.55, 1.0)  # Turquoise salt-crust
links.new(salt_ramp.outputs["Color"], final_color_mix.inputs["Factor"])
links.new(brass_tarnish_mix.outputs[2], final_color_mix.inputs[6])
links.new(final_color_mix.outputs[2], bsdf.inputs["Base Color"])

# Metallic: 1.0 for brass/tarnish, 0.0 for dielectric salt-crust
metallic_mix = nodes.new("ShaderNodeMix")
metallic_mix.data_type = 'FLOAT'
metallic_mix.location = (250, 50)
metallic_mix.inputs[2].default_value = 1.0
metallic_mix.inputs[3].default_value = 0.0
links.new(salt_ramp.outputs["Color"], metallic_mix.inputs["Factor"])
links.new(metallic_mix.outputs[0], bsdf.inputs["Metallic"])

# Non-uniform Roughness
rough_noise = nodes.new("ShaderNodeTexNoise")
rough_noise.location = (-600, -200)
rough_noise.inputs["Scale"].default_value = 7.0
rough_noise.inputs["Detail"].default_value = 6.0
rough_noise.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], rough_noise.inputs["Vector"])

rough_ramp = nodes.new("ShaderNodeValToRGB")
rough_ramp.location = (-350, -200)
rough_ramp.color_ramp.elements[0].position = 0.25
rough_ramp.color_ramp.elements[0].color = (0.20, 0.20, 0.20, 1.0)
rough_ramp.color_ramp.elements[1].position = 0.75
rough_ramp.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)
links.new(rough_noise.outputs["Fac"], rough_ramp.inputs["Fac"])

# Make salt-crust rougher (~0.85)
rough_final = nodes.new("ShaderNodeMix")
rough_final.data_type = 'FLOAT'
rough_final.location = (250, -150)
rough_final.inputs[3].default_value = 0.85
links.new(salt_ramp.outputs["Color"], rough_final.inputs["Factor"])
links.new(rough_ramp.outputs["Color"], rough_final.inputs[2])
links.new(rough_final.outputs[0], bsdf.inputs["Roughness"])

# Pitted Bump
pit_noise = nodes.new("ShaderNodeTexNoise")
pit_noise.location = (-600, -450)
pit_noise.inputs["Scale"].default_value = 32.0
pit_noise.inputs["Detail"].default_value = 8.0
pit_noise.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], pit_noise.inputs["Vector"])

pit_ramp = nodes.new("ShaderNodeValToRGB")
pit_ramp.location = (-350, -450)
pit_ramp.color_ramp.elements[0].position = 0.35
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.50
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_noise.outputs["Fac"], pit_ramp.inputs["Fac"])

bump = nodes.new("ShaderNodeBump")
bump.location = (250, -350)
bump.inputs["Strength"].default_value = 0.25
bump.inputs["Distance"].default_value = 0.01
links.new(pit_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
