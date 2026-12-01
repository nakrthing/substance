import bpy

# Ensure we have a clean material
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
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Ambient Occlusion for tarnished recesses
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-400, 350)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new("ShaderNodeValToRGB")
ao_ramp.location = (-150, 350)
ao_ramp.color_ramp.elements[0].position = 0.25
ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # Deepest recesses
ao_ramp.color_ramp.elements[1].position = 0.78
ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Exposed brass
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# Brass vs Tarnish Color Mix
brass_tarnish_mix = nodes.new("ShaderNodeMix")
brass_tarnish_mix.data_type = "RGBA"
brass_tarnish_mix.location = (120, 350)
# A = dark tarnished brown-bronze, B = warm metallic brass
brass_tarnish_mix.inputs["A"].default_value = (0.09, 0.055, 0.025, 1.0)
brass_tarnish_mix.inputs["B"].default_value = (0.76, 0.53, 0.19, 1.0)
links.new(ao_ramp.outputs["Color"], brass_tarnish_mix.inputs["Factor"])

# 2. Turquoise Salt-Crust Spots via Noise + Color Ramp
crust_noise = nodes.new("ShaderNodeTexNoise")
crust_noise.location = (-450, 50)
crust_noise.inputs["Scale"].default_value = 9.0
crust_noise.inputs["Detail"].default_value = 10.0
crust_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], crust_noise.inputs["Vector"])

crust_ramp = nodes.new("ShaderNodeValToRGB")
crust_ramp.location = (-180, 50)
crust_ramp.color_ramp.elements[0].position = 0.58
crust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # No crust
crust_ramp.color_ramp.elements[1].position = 0.68
crust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Salt crust
links.new(crust_noise.outputs["Fac"], crust_ramp.inputs["Fac"])

# Blend Brass/Tarnish with Turquoise Salt Crust
final_color_mix = nodes.new("ShaderNodeMix")
final_color_mix.data_type = "RGBA"
final_color_mix.location = (350, 220)
final_color_mix.inputs["B"].default_value = (0.18, 0.58, 0.52, 1.0)  # Turquoise verdigris/salt crust
links.new(crust_ramp.outputs["Color"], final_color_mix.inputs["Factor"])
links.new(brass_tarnish_mix.outputs["Result"], final_color_mix.inputs["A"])
links.new(final_color_mix.outputs["Result"], bsdf.inputs["Base Color"])

# 3. Metallic: 1.0 on brass/tarnish, 0.0 on salt crust
metallic_mix = nodes.new("ShaderNodeMix")
metallic_mix.data_type = "FLOAT"
metallic_mix.location = (350, 20)
metallic_mix.inputs["A"].default_value = 1.0
metallic_mix.inputs["B"].default_value = 0.0
links.new(crust_ramp.outputs["Color"], metallic_mix.inputs["Factor"])
links.new(metallic_mix.outputs["Result"], bsdf.inputs["Metallic"])

# 4. Non-uniform Roughness
# Polished brass = ~0.22, tarnished recesses = ~0.65, salt crust = ~0.88
rough_tarnish_mix = nodes.new("ShaderNodeMix")
rough_tarnish_mix.data_type = "FLOAT"
rough_tarnish_mix.location = (120, -120)
rough_tarnish_mix.inputs["A"].default_value = 0.65  # Tarnished recesses
rough_tarnish_mix.inputs["B"].default_value = 0.22  # Polished brass highlights
links.new(ao_ramp.outputs["Color"], rough_tarnish_mix.inputs["Factor"])

rough_final_mix = nodes.new("ShaderNodeMix")
rough_final_mix.data_type = "FLOAT"
rough_final_mix.location = (350, -140)
rough_final_mix.inputs["B"].default_value = 0.88  # Matte salt crust
links.new(crust_ramp.outputs["Color"], rough_final_mix.inputs["Factor"])
links.new(rough_tarnish_mix.outputs["Result"], rough_final_mix.inputs["A"])
links.new(rough_final_mix.outputs["Result"], bsdf.inputs["Roughness"])

# 5. Pitted Bump
pit_noise = nodes.new("ShaderNodeTexNoise")
pit_noise.location = (-450, -280)
pit_noise.inputs["Scale"].default_value = 28.0
pit_noise.inputs["Detail"].default_value = 12.0
pit_noise.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], pit_noise.inputs["Vector"])

bump = nodes.new("ShaderNodeBump")
bump.location = (350, -320)
bump.inputs["Strength"].default_value = 0.28
bump.inputs["Distance"].default_value = 0.01
links.new(pit_noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
