import bpy

# Clear or create material
mat_name = "OxidizedBrassPorthole"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# 1. Coordinates: Object coords + Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 2. Base: Ambient Occlusion for dark tarnished recesses vs warm brass
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-450, 350)
ao.samples = 16
ao.only_local = True
ao.inputs["Distance"].default_value = 0.35

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (-220, 350)
ao_ramp.color_ramp.elements[0].position = 0.30
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ao_ramp.color_ramp.elements[1].position = 0.78
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

mix_brass = nodes.new("ShaderNodeMix")
mix_brass.data_type = "RGBA"
mix_brass.location = (50, 350)
mix_brass.inputs["A"].default_value = (0.08, 0.05, 0.025, 1.0)  # Dark tarnished recess
mix_brass.inputs["B"].default_value = (0.74, 0.50, 0.17, 1.0)   # Warm metallic brass
links.new(ao_ramp.outputs["Color"], mix_brass.inputs["Factor"])

# 3. Masks & Layers: Turquoise salt-crust spots via Noise + Color Ramp
salt_noise = nodes.new("ShaderNodeTexNoise")
salt_noise.location = (-450, 50)
salt_noise.inputs["Scale"].default_value = 7.5
salt_noise.inputs["Detail"].default_value = 8.0
salt_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], salt_noise.inputs["Vector"])

salt_ramp = nodes.new("ShaderNodeValToRGB")
salt_ramp.location = (-220, 50)
salt_ramp.color_ramp.elements[0].position = 0.58
salt_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
salt_ramp.color_ramp.elements[1].position = 0.72
salt_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(salt_noise.outputs["Fac"], salt_ramp.inputs["Fac"])

mix_salt_color = nodes.new("ShaderNodeMix")
mix_salt_color.data_type = "RGBA"
mix_salt_color.location = (300, 250)
mix_salt_color.inputs["B"].default_value = (0.16, 0.60, 0.52, 1.0)  # Turquoise salt-crust
links.new(salt_ramp.outputs["Color"], mix_salt_color.inputs["Factor"])
links.new(mix_brass.outputs["Result"], mix_salt_color.inputs["A"])
links.new(mix_salt_color.outputs["Result"], bsdf.inputs["Base Color"])

# Metallic: 1.0 for brass/tarnish, 0.0 for salt-crust
mix_metallic = nodes.new("ShaderNodeMix")
mix_metallic.data_type = "FLOAT"
mix_metallic.location = (300, 50)
mix_metallic.inputs["A"].default_value = 1.0
mix_metallic.inputs["B"].default_value = 0.0
links.new(salt_ramp.outputs["Color"], mix_metallic.inputs["Factor"])
links.new(mix_metallic.outputs["Result"], bsdf.inputs["Metallic"])

# 4. Surface: Non-uniform Roughness (glossy brass, matte tarnish/salt)
mix_rough_base = nodes.new("ShaderNodeMix")
mix_rough_base.data_type = "FLOAT"
mix_rough_base.location = (50, -120)
mix_rough_base.inputs["A"].default_value = 0.58  # Matte tarnish
mix_rough_base.inputs["B"].default_value = 0.22  # Glossy brass highlights
links.new(ao_ramp.outputs["Color"], mix_rough_base.inputs["Factor"])

mix_rough_final = nodes.new("ShaderNodeMix")
mix_rough_final.data_type = "FLOAT"
mix_rough_final.location = (300, -120)
mix_rough_final.inputs["B"].default_value = 0.88  # Matte chalky salt-crust
links.new(salt_ramp.outputs["Color"], mix_rough_final.inputs["Factor"])
links.new(mix_rough_base.outputs["Result"], mix_rough_final.inputs["A"])
links.new(mix_rough_final.outputs["Result"], bsdf.inputs["Roughness"])

# Pitted Bump via Noise Texture + Color Ramp + Bump
pit_noise = nodes.new("ShaderNodeTexNoise")
pit_noise.location = (-450, -320)
pit_noise.inputs["Scale"].default_value = 26.0
pit_noise.inputs["Detail"].default_value = 10.0
pit_noise.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], pit_noise.inputs["Vector"])

pit_ramp = nodes.new("ShaderNodeValToRGB")
pit_ramp.location = (-220, -320)
pit_ramp.color_ramp.elements[0].position = 0.35
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.55
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_noise.outputs["Fac"], pit_ramp.inputs["Fac"])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -320)
bump.inputs["Strength"].default_value = 0.28
bump.inputs["Distance"].default_value = 0.015
links.new(pit_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
