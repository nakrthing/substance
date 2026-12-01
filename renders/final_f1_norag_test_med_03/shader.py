import bpy

# Create or replace material
mat_name = "ZebraWood"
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

# Texture Coordinate & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-600, 0)
mapping.inputs["Scale"].default_value = (1.0, 5.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise Texture for distortion
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-400, -220)
noise.inputs["Scale"].default_value = 3.5
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Scale noise vector and add to mapping vector
vec_scale = nodes.new("ShaderNodeVectorMath")
vec_scale.location = (-200, -220)
vec_scale.operation = 'SCALE'
vec_scale.inputs["Scale"].default_value = 0.15
links.new(noise.outputs["Color"], vec_scale.inputs[0])

vec_add = nodes.new("ShaderNodeVectorMath")
vec_add.location = (-20, -60)
vec_add.operation = 'ADD'
links.new(mapping.outputs["Vector"], vec_add.inputs[0])
links.new(vec_scale.outputs["Vector"], vec_add.inputs[1])

# Wave Texture for zebra-wood bands
wave = nodes.new("ShaderNodeTexWave")
wave.location = (160, 0)
wave.wave_type = 'BANDS'
wave.bands_direction = 'X'
wave.wave_profile = 'SIN'
wave.inputs["Scale"].default_value = 4.0
wave.inputs["Distortion"].default_value = 2.5
wave.inputs["Detail"].default_value = 4.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(vec_add.outputs["Vector"], wave.inputs["Vector"])

# Color Ramp for warm tan and dark brown zebra-wood bands
ramp = nodes.new("ShaderNodeValToRGB")
ramp.location = (360, 180)
cr = ramp.color_ramp
cr.elements[0].position = 0.0
cr.elements[0].color = (0.07, 0.03, 0.012, 1.0)   # Dark brown
cr.elements[1].position = 0.35
cr.elements[1].color = (0.28, 0.14, 0.05, 1.0)    # Medium warm brown

e2 = cr.elements.new(0.65)
e2.color = (0.56, 0.34, 0.16, 1.0)                # Warm tan

e3 = cr.elements.new(0.88)
e3.color = (0.09, 0.04, 0.015, 1.0)               # Dark brown band

links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Non-uniform Roughness
map_range = nodes.new("ShaderNodeMapRange")
map_range.location = (360, -60)
map_range.inputs["From Min"].default_value = 0.0
map_range.inputs["From Max"].default_value = 1.0
map_range.inputs["To Min"].default_value = 0.25
map_range.inputs["To Max"].default_value = 0.45
links.new(wave.outputs["Fac"], map_range.inputs["Value"])
links.new(map_range.outputs["Result"], bsdf.inputs["Roughness"])

# Fine Bump
bump = nodes.new("ShaderNodeBump")
bump.location = (360, -280)
bump.inputs["Strength"].default_value = 0.15
bump.inputs["Distance"].default_value = 0.01
links.new(wave.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
