import bpy

# Ensure we have a clean material
mat_name = "ZebraWood"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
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
bsdf.inputs["Roughness"].default_value = 0.38
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-600, 0)
# Stretch along Z to elongate wood grain
mapping.inputs["Scale"].default_value = (1.5, 1.5, 0.35)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise Texture for organic grain distortion
noise_distort = nodes.new("ShaderNodeTexNoise")
noise_distort.location = (-400, -200)
noise_distort.inputs["Scale"].default_value = 3.5
noise_distort.inputs["Detail"].default_value = 6.0
noise_distort.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

# Mix original vector with noise for controlled distortion
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-200, 0)
mix_vec.inputs["Factor"].default_value = 0.18
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_distort.outputs["Color"], mix_vec.inputs["B"])

# Wave Texture for zebra-wood bands
wave = nodes.new("ShaderNodeTexWave")
wave.location = (0, 100)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 4.5
wave.inputs["Distortion"].default_value = 4.0
wave.inputs["Detail"].default_value = 4.0
wave.inputs["Detail Scale"].default_value = 1.5
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Color Ramp for warm tan and dark brown zebra-wood bands
ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (250, 150)
cr = ramp.color_ramp
cr.interpolation = "B_SPLINE"

# Configure stops: dark brown and warm tan
cr.elements[0].position = 0.15
cr.elements[0].color = (0.045, 0.022, 0.010, 1.0)  # Dark brown

cr.elements[1].position = 0.48
cr.elements[1].color = (0.42, 0.24, 0.10, 1.0)     # Warm tan

stop2 = cr.elements.new(0.68)
stop2.color = (0.28, 0.14, 0.055, 1.0)             # Medium-warm brown

stop3 = cr.elements.new(0.88)
stop3.color = (0.05, 0.025, 0.012, 1.0)            # Dark brown

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Fine grain Bump
fine_noise = nodes.new("ShaderNodeTexNoise")
fine_noise.location = (0, -250)
fine_noise.inputs["Scale"].default_value = 85.0
fine_noise.inputs["Detail"].default_value = 8.0
fine_noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], fine_noise.inputs["Vector"])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -200)
bump.inputs["Strength"].default_value = 0.12
bump.inputs["Distance"].default_value = 0.005
links.new(fine_noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
