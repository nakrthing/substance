import bpy

# Clear or create material
mat_name = "Oxidized_Brass_Porthole"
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

# 1. Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 2. Ambient Occlusion for tarnished recesses
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-450, 350)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.35

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (-200, 350)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # Deep recess
ao_ramp.color_ramp.elements[1].position = 0.78
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Exposed brass
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Brass vs Tarnish Color
mix_brass_tarnish = nodes.new("ShaderNodeMix")
mix_brass_tarnish.data_type = "RGBA"
mix_brass_tarnish.location = (50, 350)
mix_brass_tarnish.inputs["A"].default_value = (0.055, 0.038, 0.022, 1.0)  # Dark tarnished recess
mix_brass_tarnish.inputs["B"].default_value = (0.68, 0.45, 0.16, 1.0)    # Warm metallic brass
links.new(ao_ramp.outputs["Color"], mix_brass_tarnish.inputs["Factor"])

# 3. Turquoise Salt-Crust Spots (Noise + sharp Color Ramp)
crust_noise = nodes.new("ShaderNodeTexNoise")
crust_noise.location = (-450, 50)
crust_noise.inputs["Scale"].default_value = 6.5
crust_noise.inputs["Detail"].default_value = 8.0
crust_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], crust_noise.inputs["Vector"])

crust_ramp = nodes.new("ShaderNodeValToRGB")
crust_ramp.location = (-200, 50)
crust_ramp.color_ramp.elements[0].position = 0.60
crust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
crust_ramp.color_ramp.elements[1].position = 0.68
crust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(crust_noise.outputs["Fac"], crust_ramp.inputs["Fac"])

# Blend Base Color with Turquoise Salt-Crust
mix_crust_color = nodes.new("ShaderNodeMix")
mix_crust_color.data_type = "RGBA"
mix_crust_color.location = (300, 250)
mix_crust_color.inputs["B"].default_value = (0.12, 0.52, 0.46, 1.0)  # Turquoise salt-crust
links.new(crust_ramp.outputs["Color"], mix_crust_color.inputs["Factor"])
links.new(mix_brass_tarnish.outputs["Result"], mix_crust_color.inputs["A"])
links.new(mix_crust_color.outputs["Result"], bsdf.inputs["Base Color"])

# Metallic: 1.0 on brass/tarnish, 0.0 on salt-crust
mix_metallic = nodes.new("ShaderNodeMix")
mix_metallic.data_type = "FLOAT"
mix_metallic.location = (300, 50)
mix_metallic.inputs["A"].default_value = 1.0
mix_metallic.inputs["B"].default_value = 0.0
links.new(crust_ramp.outputs["Color"], mix_metallic.inputs["Factor"])
links.new(mix_metallic.outputs["Result"], bsdf.inputs["Metallic"])

# 4. Non-uniform Roughness
# Base roughness from AO (recesses rougher ~0.65, exposed brass ~0.22)
mix_rough_ao = nodes.new("ShaderNodeMix")
mix_rough_ao.data_type = "FLOAT"
mix_rough_ao.location = (50, -120)
mix_rough_ao.inputs["A"].default_value = 0.65  # Tarnished recess
mix_rough_ao.inputs["B"].default_value = 0.22  # Polished/exposed brass
links.new(ao_ramp.outputs["Color"], mix_rough_ao.inputs["Factor"])

# Crust roughness (~0.90)
mix_rough_crust = nodes.new("ShaderNodeMix")
mix_rough_crust.data_type = "FLOAT"
mix_rough_crust.location = (300, -120)
mix_rough_crust.inputs["B"].default_value = 0.90
links.new(crust_ramp.outputs["Color"], mix_rough_crust.inputs["Factor"])
links.new(mix_rough_ao.outputs["Result"], mix_rough_crust.inputs["A"])
links.new(mix_rough_crust.outputs["Result"], bsdf.inputs["Roughness"])

# 5. Pitted Bump (Voronoi + Noise)
pit_voronoi = nodes.new("ShaderNodeTexVoronoi")
pit_voronoi.location = (-450, -320)
pit_voronoi.inputs["Scale"].default_value = 35.0
links.new(mapping.outputs["Vector"], pit_voronoi.inputs["Vector"])

pit_ramp = nodes.new("ShaderNodeValToRGB")
pit_ramp.location = (-200, -320)
pit_ramp.color_ramp.elements[0].position = 0.0
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.25
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(pit_voronoi.outputs["Distance"], pit_ramp.inputs["Fac"])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -320)
bump.inputs["Strength"].default_value = 0.35
bump.inputs["Distance"].default_value = 0.02
links.new(pit_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
