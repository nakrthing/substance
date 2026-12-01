import bpy

# Create or replace material
mat_name = "Oxidized_Brass_Porthole"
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

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Ambient Occlusion for dark tarnished recesses
ao = nodes.new(type="ShaderNodeAmbientOcclusion")
ao.location = (-450, 350)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new(type="ShaderNodeValToRGB")
ao_ramp.location = (-200, 350)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.75
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Mix dark tarnish and warm brass highlights
brass_mix = nodes.new(type="ShaderNodeMix")
brass_mix.data_type = "RGBA"
brass_mix.location = (100, 300)
brass_mix.inputs[6].default_value = (0.06, 0.045, 0.025, 1.0)  # Dark tarnished recess
brass_mix.inputs[7].default_value = (0.78, 0.56, 0.22, 1.0)    # Warm metallic brass
links.new(ao_ramp.outputs["Color"], brass_mix.inputs[0])

# Noise Texture + Color Ramp for turquoise salt-crust spots
salt_noise = nodes.new(type="ShaderNodeTexNoise")
salt_noise.location = (-450, 50)
salt_noise.inputs["Scale"].default_value = 6.5
salt_noise.inputs["Detail"].default_value = 10.0
salt_noise.inputs["Roughness"].default_value = 0.65
salt_noise.inputs["Distortion"].default_value = 0.3
links.new(mapping.outputs["Vector"], salt_noise.inputs["Vector"])

salt_ramp = nodes.new(type="ShaderNodeValToRGB")
salt_ramp.location = (-200, 50)
salt_ramp.color_ramp.elements[0].position = 0.56
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.65
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(salt_noise.outputs["Fac"], salt_ramp.inputs["Fac"])

# Richer, more saturated color variation for turquoise salt-crust
salt_color_ramp = nodes.new(type="ShaderNodeValToRGB")
salt_color_ramp.location = (-200, -180)
salt_color_ramp.color_ramp.elements[0].position = 0.3
salt_color_ramp.color_ramp.elements[0].color = (0.04, 0.42, 0.38, 1.0)  # Deep saturated verdigris
salt_color_ramp.color_ramp.elements[1].position = 0.75
salt_color_ramp.color_ramp.elements[1].color = (0.15, 0.72, 0.64, 1.0)  # Saturated turquoise salt-crust
links.new(salt_noise.outputs["Fac"], salt_color_ramp.inputs["Fac"])

# Combine Brass/Tarnish with Turquoise Salt-Crust
final_color_mix = nodes.new(type="ShaderNodeMix")
final_color_mix.data_type = "RGBA"
final_color_mix.location = (350, 200)
links.new(salt_ramp.outputs["Color"], final_color_mix.inputs[0])
links.new(brass_mix.outputs[2], final_color_mix.inputs[6])
links.new(salt_color_ramp.outputs["Color"], final_color_mix.inputs[7])
links.new(final_color_mix.outputs[2], bsdf.inputs["Base Color"])

# Metallic: 1.0 on brass/tarnish, 0.0 on dielectric salt-crust
metallic_mix = nodes.new(type="ShaderNodeMix")
metallic_mix.data_type = "FLOAT"
metallic_mix.location = (350, 0)
metallic_mix.inputs[2].default_value = 1.0  # Brass metallic
metallic_mix.inputs[3].default_value = 0.0  # Salt-crust dielectric
links.new(salt_ramp.outputs["Color"], metallic_mix.inputs[0])
links.new(metallic_mix.outputs[0], bsdf.inputs["Metallic"])

# Non-uniform Roughness: low on brass highlights, higher on tarnish, matte chalky on salt-crust
brass_rough_mix = nodes.new(type="ShaderNodeMix")
brass_rough_mix.data_type = "FLOAT"
brass_rough_mix.location = (100, -100)
brass_rough_mix.inputs[2].default_value = 0.55  # Tarnished recesses
brass_rough_mix.inputs[3].default_value = 0.22  # Polished brass highlights
links.new(ao_ramp.outputs["Color"], brass_rough_mix.inputs[0])

final_rough_mix = nodes.new(type="ShaderNodeMix")
final_rough_mix.data_type = "FLOAT"
final_rough_mix.location = (350, -150)
final_rough_mix.inputs[3].default_value = 0.96  # Matte chalky salt-crust
links.new(salt_ramp.outputs["Color"], final_rough_mix.inputs[0])
links.new(brass_rough_mix.outputs[0], final_rough_mix.inputs[2])
links.new(final_rough_mix.outputs[0], bsdf.inputs["Roughness"])

# Pitted Bump via Voronoi + Noise
pit_voronoi = nodes.new(type="ShaderNodeTexVoronoi")
pit_voronoi.location = (-450, -400)
pit_voronoi.inputs["Scale"].default_value = 18.0
links.new(mapping.outputs["Vector"], pit_voronoi.inputs["Vector"])

pit_ramp = nodes.new(type="ShaderNodeValToRGB")
pit_ramp.location = (-200, -400)
pit_ramp.color_ramp.elements[0].position = 0.0
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.35
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_voronoi.outputs["Distance"], pit_ramp.inputs["Fac"])

bump_mix = nodes.new(type="ShaderNodeMix")
bump_mix.data_type = "FLOAT"
bump_mix.location = (100, -350)
bump_mix.inputs[0].default_value = 0.45
links.new(pit_ramp.outputs["Color"], bump_mix.inputs[2])
links.new(salt_noise.outputs["Fac"], bump_mix.inputs[3])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (350, -350)
bump.inputs["Strength"].default_value = 0.35
bump.inputs["Distance"].default_value = 0.015
links.new(bump_mix.outputs[0], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
