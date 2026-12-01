import bpy

# Ensure material exists and is clean
mat_name = "Concentric_Machined_Steel"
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
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["Base Color"].default_value = (0.84, 0.86, 0.88, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Anisotropic"].default_value = 0.88
bsdf.inputs["Anisotropic Rotation"].default_value = 0.0

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Concentric Rings Wave Texture (Z-axis)
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-450, 150)
wave.wave_type = 'RINGS'
wave.rings_direction = 'Z'
wave.wave_profile = 'SIN'
wave.inputs["Scale"].default_value = 48.0
wave.inputs["Distortion"].default_value = 0.2
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

# Fine Noise Texture for micro-scratches / machining grain
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-450, -150)
noise.inputs["Scale"].default_value = 220.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Combine Wave + fine Noise
mix_pattern = nodes.new("ShaderNodeMix")
mix_pattern.data_type = 'FLOAT'
mix_pattern.location = (-180, 50)
mix_pattern.inputs["Factor"].default_value = 0.2
links.new(wave.outputs["Fac"], mix_pattern.inputs["A"])
links.new(noise.outputs["Fac"], mix_pattern.inputs["B"])

# Roughness ColorRamp (0.08 - 0.24) for clearer brushed machined sheen
ramp_rough = nodes.new("ShaderNodeValToRGB")
ramp_rough.location = (80, 150)
ramp_rough.color_ramp.elements[0].position = 0.15
ramp_rough.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
ramp_rough.color_ramp.elements[1].position = 0.85
ramp_rough.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)
links.new(mix_pattern.outputs["Result"], ramp_rough.inputs["Fac"])
links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])

# Bump for fine concentric machining grooves
bump = nodes.new("ShaderNodeBump")
bump.location = (320, -150)
bump.inputs["Strength"].default_value = 0.14
bump.inputs["Distance"].default_value = 0.0015
links.new(mix_pattern.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
