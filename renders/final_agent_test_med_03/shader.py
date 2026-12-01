import bpy

# Ensure material exists
mat_name = "ZebraWood"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links

# Clear default nodes
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (800, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (500, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# 1. Coordinates & Mapping (stretched along Z for wood grain)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.8, 1.8, 0.35)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise Texture to warp coordinates organically
noise_warp = nodes.new("ShaderNodeTexNoise")
noise_warp.location = (-500, -180)
noise_warp.inputs["Scale"].default_value = 3.5
noise_warp.inputs["Detail"].default_value = 4.0
noise_warp.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_warp.inputs["Vector"])

# Mix Mapping Vector with Noise Color for subtle coordinate distortion
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-300, 0)
mix_vec.inputs["Factor"].default_value = 0.12
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_warp.outputs["Color"], mix_vec.inputs["B"])

# 2. Wave Texture for Zebra-Wood Bands
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-100, 100)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 2.8
wave.inputs["Distortion"].default_value = 4.5
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Detail Scale"].default_value = 1.5
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# ColorRamp with alternating warm tan and dark brown stops
ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (150, 200)
cr = ramp.color_ramp
cr.interpolation = "LINEAR"

# Configure stops: alternating warm tan and dark brown
cr.elements[0].position = 0.0
cr.elements[0].color = (0.045, 0.020, 0.008, 1.0)  # Dark brown

cr.elements[1].position = 0.25
cr.elements[1].color = (0.48, 0.29, 0.13, 1.0)     # Warm tan

s2 = cr.elements.new(0.48)
s2.color = (0.06, 0.025, 0.010, 1.0)               # Dark brown

s3 = cr.elements.new(0.72)
s3.color = (0.55, 0.34, 0.16, 1.0)                 # Lighter warm tan

s4 = cr.elements.new(0.92)
s4.color = (0.05, 0.022, 0.009, 1.0)               # Dark brown

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# 3. Surface: Non-uniform Roughness (0.30 - 0.55)
rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (180, -40)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.30
rough_map.inputs["To Max"].default_value = 0.55
links.new(wave.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Fine Bump from Wave Texture
bump = nodes.new("ShaderNodeBump")
bump.location = (250, -240)
bump.inputs["Strength"].default_value = 0.08
bump.inputs["Distance"].default_value = 0.005
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
