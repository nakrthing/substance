import bpy

# Create material
mat = bpy.data.materials.new(name="ZebraWood")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.5
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate & Mapping
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
# Stretch along Z axis to form elongated wood grain
mapping.inputs["Scale"].default_value = (1.5, 1.5, 0.25)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Large-scale Noise Texture to organically warp the grain vector
warp_noise = nodes.new(type="ShaderNodeTexNoise")
warp_noise.location = (-500, -200)
warp_noise.inputs["Scale"].default_value = 2.5
warp_noise.inputs["Detail"].default_value = 4.0
warp_noise.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], warp_noise.inputs["Vector"])

# Mix Mapping vector with Noise Color for organic waviness
mix_vec = nodes.new(type="ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-300, 0)
mix_vec.inputs["Factor"].default_value = 0.12
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(warp_noise.outputs["Color"], mix_vec.inputs["B"])

# Wave Texture for zebra-wood stripes
wave = nodes.new(type="ShaderNodeTexWave")
wave.location = (-100, 100)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 4.5
wave.inputs["Distortion"].default_value = 4.0
wave.inputs["Detail"].default_value = 3.0
wave.inputs["Detail Scale"].default_value = 1.5
wave.inputs["Detail Roughness"].default_value = 0.5
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Color Ramp for warm tan and dark brown zebra-wood bands
ramp = nodes.new(type="ShaderNodeValToRGB")
ramp.location = (180, 200)
cr = ramp.color_ramp
cr.elements[0].position = 0.18
cr.elements[0].color = (0.045, 0.020, 0.008, 1.0)  # Dark brown
cr.elements[1].position = 0.52
cr.elements[1].color = (0.360, 0.200, 0.085, 1.0)  # Warm tan

e_mid = cr.elements.new(0.35)
e_mid.color = (0.140, 0.068, 0.025, 1.0)  # Mid brown transition

e_hi = cr.elements.new(0.82)
e_hi.color = (0.450, 0.270, 0.120, 1.0)  # Light warm tan highlight

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Roughness variation (satin wood finish: 0.32 to 0.52)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (180, -40)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.52
rough_map.inputs["To Max"].default_value = 0.32
links.new(wave.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Fine Bump from wood grain
bump = nodes.new(type="ShaderNodeBump")
bump.location = (350, -240)
bump.inputs["Strength"].default_value = 0.08
bump.inputs["Distance"].default_value = 0.005
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
