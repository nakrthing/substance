import bpy

mat = bpy.data.materials.new(name="OxidizedBrassPorthole")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# Ambient Occlusion for dark tarnished recesses
ao = nodes.new(type="ShaderNodeAmbientOcclusion")
ao.location = (-550, 300)
ao.samples = 16
ao.only_local = True
ao.inputs["Distance"].default_value = 0.2

ao_ramp = nodes.new(type="ShaderNodeValToRGB")
ao_ramp.location = (-300, 300)
ao_ramp.color_ramp.elements[0].position = 0.35
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.75
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Noise + ColorRamp for turquoise salt-crust spots
salt_noise = nodes.new(type="ShaderNodeTexNoise")
salt_noise.location = (-550, 0)
salt_noise.inputs["Scale"].default_value = 18.0
salt_noise.inputs["Detail"].default_value = 8.0
salt_noise.inputs["Roughness"].default_value = 0.65
salt_noise.inputs["Distortion"].default_value = 0.2
links.new(tex_coord.outputs["Object"], salt_noise.inputs["Vector"])

salt_ramp = nodes.new(type="ShaderNodeValToRGB")
salt_ramp.location = (-300, 0)
salt_ramp.color_ramp.elements[0].position = 0.58
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.72
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(salt_noise.outputs["Fac"], salt_ramp.inputs["Fac"])

# Base Color: mix dark tarnish and warm metallic brass via AO
mix_brass_tarnish = nodes.new(type="ShaderNodeMix")
mix_brass_tarnish.data_type = "RGBA"
mix_brass_tarnish.location = (50, 300)
mix_brass_tarnish.inputs[6].default_value = (0.09, 0.06, 0.03, 1.0)  # Dark tarnished recess
mix_brass_tarnish.inputs[7].default_value = (0.72, 0.50, 0.18, 1.0)  # Warm metallic brass
links.new(ao_ramp.outputs["Color"], mix_brass_tarnish.inputs[0])

# Base Color: mix in turquoise salt-crust spots
mix_salt_color = nodes.new(type="ShaderNodeMix")
mix_salt_color.data_type = "RGBA"
mix_salt_color.location = (300, 250)
mix_salt_color.inputs[7].default_value = (0.14, 0.62, 0.55, 1.0)  # Turquoise salt-crust
links.new(salt_ramp.outputs["Color"], mix_salt_color.inputs[0])
links.new(mix_brass_tarnish.outputs[2], mix_salt_color.inputs[6])
links.new(mix_salt_color.outputs[2], bsdf.inputs["Base Color"])

# Metallic: tarnished=0.4, brass=1.0, salt-crust=0.0
mix_metal_ao = nodes.new(type="ShaderNodeMix")
mix_metal_ao.data_type = "FLOAT"
mix_metal_ao.location = (50, 50)
mix_metal_ao.inputs[2].default_value = 0.4
mix_metal_ao.inputs[3].default_value = 1.0
links.new(ao_ramp.outputs["Color"], mix_metal_ao.inputs[0])

mix_metal_salt = nodes.new(type="ShaderNodeMix")
mix_metal_salt.data_type = "FLOAT"
mix_metal_salt.location = (300, 50)
mix_metal_salt.inputs[3].default_value = 0.0
links.new(salt_ramp.outputs["Color"], mix_metal_salt.inputs[0])
links.new(mix_metal_ao.outputs[0], mix_metal_salt.inputs[2])
links.new(mix_metal_salt.outputs[0], bsdf.inputs["Metallic"])

# Roughness: tarnished=0.65, brass=0.22, salt-crust=0.85
mix_rough_ao = nodes.new(type="ShaderNodeMix")
mix_rough_ao.data_type = "FLOAT"
mix_rough_ao.location = (50, -150)
mix_rough_ao.inputs[2].default_value = 0.65
mix_rough_ao.inputs[3].default_value = 0.22
links.new(ao_ramp.outputs["Color"], mix_rough_ao.inputs[0])

mix_rough_salt = nodes.new(type="ShaderNodeMix")
mix_rough_salt.data_type = "FLOAT"
mix_rough_salt.location = (300, -150)
mix_rough_salt.inputs[3].default_value = 0.85
links.new(salt_ramp.outputs["Color"], mix_rough_salt.inputs[0])
links.new(mix_rough_ao.outputs[0], mix_rough_salt.inputs[2])
links.new(mix_rough_salt.outputs[0], bsdf.inputs["Roughness"])

# Pitted Bump
pit_noise = nodes.new(type="ShaderNodeTexNoise")
pit_noise.location = (-550, -300)
pit_noise.inputs["Scale"].default_value = 65.0
pit_noise.inputs["Detail"].default_value = 10.0
pit_noise.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], pit_noise.inputs["Vector"])

pit_ramp = nodes.new(type="ShaderNodeValToRGB")
pit_ramp.location = (-300, -300)
pit_ramp.color_ramp.elements[0].position = 0.45
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.60
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_noise.outputs["Fac"], pit_ramp.inputs["Fac"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (300, -350)
bump.inputs["Strength"].default_value = 0.25
bump.inputs["Distance"].default_value = 0.01
links.new(pit_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
