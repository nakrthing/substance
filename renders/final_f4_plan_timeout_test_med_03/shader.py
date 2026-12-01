import bpy

# Ensure material exists or create a new one
mat_name = "ZebraWood"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear existing nodes
nodes.clear()

# Create Output and Principled BSDF
output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (600, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (300, 0)
links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

# 1. Coordinates & Mapping (stretched along Z for elongated wood grain)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 0.25)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# 2. Noise Texture for organic grain distortion
noise_distort = nodes.new(type="ShaderNodeTexNoise")
noise_distort.location = (-500, -180)
noise_distort.inputs["Scale"].default_value = 3.5
noise_distort.inputs["Detail"].default_value = 6.0
noise_distort.inputs["Roughness"].default_value = 0.6

# Mix Mapping Vector with Noise Color for subtle organic warp
mix_vec = nodes.new(type="ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-300, 0)
mix_vec.inputs["Factor"].default_value = 0.08
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_distort.outputs["Color"], mix_vec.inputs["B"])
links.new(mapping.outputs["Vector"], noise_distort.inputs["Vector"])

# 3. Wave Texture (Bands) for zebra-wood stripes
wave = nodes.new(type="ShaderNodeTexWave")
wave.location = (-100, 100)
wave.wave_type = "BANDS"
wave.bands_direction = "X"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 4.5
wave.inputs["Distortion"].default_value = 4.2
wave.inputs["Detail"].default_value = 4.0
wave.inputs["Detail Scale"].default_value = 1.5
wave.inputs["Detail Roughness"].default_value = 0.5
links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])

# 4. Color Ramp for alternating warm tan and dark brown zebra-wood bands
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (50, 220)
cr = color_ramp.color_ramp
cr.interpolation = "LINEAR"

# Configure stops
cr.elements[0].position = 0.15
cr.elements[0].color = (0.045, 0.020, 0.009, 1.0)  # Deep dark brown

cr.elements[1].position = 0.85
cr.elements[1].color = (0.52, 0.31, 0.14, 1.0)     # Warm golden tan

# Add intermediate stops for sharper zebra-wood banding
e1 = cr.elements.new(0.32)
e1.color = (0.45, 0.25, 0.11, 1.0)                 # Warm tan

e2 = cr.elements.new(0.50)
e2.color = (0.07, 0.032, 0.014, 1.0)               # Dark brown

e3 = cr.elements.new(0.68)
e3.color = (0.48, 0.28, 0.12, 1.0)                 # Warm tan

links.new(wave.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# 5. Subtle non-uniform Roughness
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (50, -40)
rough_map.inputs["From Min"].default_value = 0.0
rough_map.inputs["From Max"].default_value = 1.0
rough_map.inputs["To Min"].default_value = 0.38
rough_map.inputs["To Max"].default_value = 0.56
links.new(wave.outputs["Fac"], rough_map.inputs["Value"])
links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

# 6. Fine Bump for wood pores/grain relief
bump = nodes.new(type="ShaderNodeBump")
bump.location = (50, -260)
bump.inputs["Strength"].default_value = 0.12
bump.inputs["Distance"].default_value = 0.005
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
