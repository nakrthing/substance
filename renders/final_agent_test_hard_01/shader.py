import bpy

# Create or replace material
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
out_node = nodes.new(type="ShaderNodeOutputMaterial")
out_node.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 1. Ambient Occlusion for tarnished recesses vs warm brass highlights
ao = nodes.new(type="ShaderNodeAmbientOcclusion")
ao.location = (-350, 300)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

ao_ramp = nodes.new(type="ShaderNodeValToRGB")
ao_ramp.location = (-100, 300)
ao_ramp.color_ramp.elements[0].position = 0.35
ao_ramp.color_ramp.elements[0].color = (0.045, 0.028, 0.015, 1.0)  # Dark tarnished recess
ao_ramp.color_ramp.elements[1].position = 0.78
ao_ramp.color_ramp.elements[1].color = (0.74, 0.52, 0.19, 1.0)    # Warm metallic brass
links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

# 2. Turquoise salt-crust spots via Noise + ColorRamp
crust_noise = nodes.new(type="ShaderNodeTexNoise")
crust_noise.location = (-350, 0)
crust_noise.inputs["Scale"].default_value = 10.0
crust_noise.inputs["Detail"].default_value = 8.0
crust_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], crust_noise.inputs["Vector"])

crust_ramp = nodes.new(type="ShaderNodeValToRGB")
crust_ramp.location = (-100, 0)
crust_ramp.color_ramp.elements[0].position = 0.54
crust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
crust_ramp.color_ramp.elements[1].position = 0.62
crust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(crust_noise.outputs["Fac"], crust_ramp.inputs["Fac"])

# Mix Base Brass/Tarnish with Turquoise Salt-Crust
color_mix = nodes.new(type="ShaderNodeMix")
color_mix.data_type = "RGBA"
color_mix.location = (250, 220)
color_mix.inputs["B"].default_value = (0.14, 0.58, 0.50, 1.0)  # Turquoise salt-crust
links.new(crust_ramp.outputs["Color"], color_mix.inputs["Factor"])
links.new(ao_ramp.outputs["Color"], color_mix.inputs["A"])
links.new(color_mix.outputs["Result"], bsdf.inputs["Base Color"])

# 3. Metallic: 1.0 on brass/tarnish, 0.0 on salt-crust
metal_mix = nodes.new(type="ShaderNodeMix")
metal_mix.data_type = "FLOAT"
metal_mix.location = (250, 20)
metal_mix.inputs["A"].default_value = 1.0
metal_mix.inputs["B"].default_value = 0.0
links.new(crust_ramp.outputs["Color"], metal_mix.inputs["Factor"])
links.new(metal_mix.outputs["Result"], bsdf.inputs["Metallic"])

# 4. Roughness: low on brass highlights (0.20), higher in recesses (0.58), chalky on salt-crust (0.94)
ao_rough_ramp = nodes.new(type="ShaderNodeValToRGB")
ao_rough_ramp.location = (-100, -220)
ao_rough_ramp.color_ramp.elements[0].position = 0.35
ao_rough_ramp.color_ramp.elements[0].color = (0.58, 0.58, 0.58, 1.0)  # Tarnish roughness
ao_rough_ramp.color_ramp.elements[1].position = 0.78
ao_rough_ramp.color_ramp.elements[1].color = (0.20, 0.20, 0.20, 1.0)  # Brass highlight roughness
links.new(ao.outputs["AO"], ao_rough_ramp.inputs["Fac"])

rough_mix = nodes.new(type="ShaderNodeMix")
rough_mix.data_type = "FLOAT"
rough_mix.location = (250, -160)
rough_mix.inputs["B"].default_value = 0.94  # Chalky salt-crust
links.new(crust_ramp.outputs["Color"], rough_mix.inputs["Factor"])
links.new(ao_rough_ramp.outputs["Color"], rough_mix.inputs["A"])
links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])

# 5. Pitted Bump via Noise Texture + ColorRamp
bump_noise = nodes.new(type="ShaderNodeTexNoise")
bump_noise.location = (-350, -420)
bump_noise.inputs["Scale"].default_value = 32.0
bump_noise.inputs["Detail"].default_value = 10.0
bump_noise.inputs["Roughness"].default_value = 0.7
links.new(mapping.outputs["Vector"], bump_noise.inputs["Vector"])

bump_ramp = nodes.new(type="ShaderNodeValToRGB")
bump_ramp.location = (-100, -420)
bump_ramp.color_ramp.elements[0].position = 0.35
bump_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
bump_ramp.color_ramp.elements[1].position = 0.65
bump_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(bump_noise.outputs["Fac"], bump_ramp.inputs["Fac"])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (250, -360)
bump.inputs["Strength"].default_value = 0.55
bump.inputs["Distance"].default_value = 0.03
links.new(bump_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
