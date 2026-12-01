import bpy

# Create or replace material
mat_name = "Nero_Marquina_Marble"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.486
bsdf.inputs["Coat Weight"].default_value = 0.4
bsdf.inputs["Coat Roughness"].default_value = 0.03
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-800, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise Texture for vector distortion (lightning-like irregularity)
noise_distort = nodes.new("ShaderNodeTexNoise")
noise_distort.location = (-550, -180)
noise_distort.inputs["Scale"].default_value = 2.8
noise_distort.inputs["Detail"].default_value = 8.0
noise_distort.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

# Mix original vector with noise-distorted vector
mix_vec = nodes.new("ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-320, 0)
mix_vec.inputs["Factor"].default_value = 0.25
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_distort.outputs["Color"], mix_vec.inputs["B"])

# Wave Texture (Bands) for crisp lightning veins
wave = nodes.new("ShaderNodeTexWave")
wave.location = (-100, 120)
wave.wave_type = "BANDS"
wave.bands_direction = "DIAGONAL"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 2.2
wave.inputs["Distortion"].default_value = 6.5
wave.inputs["Detail"].default_value = 6.0
wave.inputs["Detail Scale"].default_value = 2.0
wave.inputs["Detail Roughness"].default_value = 0.55
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# Tight Color Ramp for Nero Marquina black base & thin, crisp golden-white veins
ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (180, 180)
cr = ramp.color_ramp
cr.elements[0].position = 0.945
cr.elements[0].color = (0.008, 0.008, 0.010, 1.0)  # Deep Nero Marquina black
cr.elements[1].position = 0.975
cr.elements[1].color = (0.72, 0.50, 0.20, 1.0)     # Warm golden edge

e_white = cr.elements.new(0.992)
e_white.color = (0.98, 0.94, 0.85, 1.0)            # Crisp golden-white core

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle Roughness variation (0.05 - 0.12)
noise_rough = nodes.new("ShaderNodeTexNoise")
noise_rough.location = (-100, -180)
noise_rough.inputs["Scale"].default_value = 12.0
noise_rough.inputs["Detail"].default_value = 4.0
links.new(mapping.outputs["Vector"], noise_rough.inputs["Vector"])

rough_map = nodes.new("ShaderNodeMapRange")
rough_map.location = (180, -140)
rough_map.inputs["From Min"].default_value = 0.3
rough_map.inputs["From Max"].default_value = 0.7
rough_map.inputs["To Min"].default_value = 0.05
rough_map.inputs["To Max"].default_value = 0.12
links.new(noise_rough.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# Gentle Bump along the veins
bump = nodes.new("ShaderNodeBump")
bump.location = (350, -280)
bump.inputs["Strength"].default_value = 0.05
bump.inputs["Distance"].default_value = 0.005
links.new(ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
