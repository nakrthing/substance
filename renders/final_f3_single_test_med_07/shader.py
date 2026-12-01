import bpy
import math

# Create or get material
mat_name = "BrushedConcentricStainlessSteel"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (550, 0)
bsdf.inputs["Base Color"].default_value = (0.68, 0.70, 0.72, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["Anisotropic"].default_value = 0.85
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinate (Object)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

# --- Radial Anisotropic Rotation ---
sep_xyz = nodes.new(type="ShaderNodeSeparateXYZ")
sep_xyz.location = (-550, 250)
links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

atan2 = nodes.new(type="ShaderNodeMath")
atan2.operation = "ARCTAN2"
atan2.location = (-350, 250)
links.new(sep_xyz.outputs["Y"], atan2.inputs[0])
links.new(sep_xyz.outputs["X"], atan2.inputs[1])

map_rot = nodes.new(type="ShaderNodeMapRange")
map_rot.location = (-150, 250)
map_rot.inputs["From Min"].default_value = -math.pi
map_rot.inputs["From Max"].default_value = math.pi
map_rot.inputs["To Min"].default_value = 0.0
map_rot.inputs["To Max"].default_value = 1.0
links.new(atan2.outputs["Value"], map_rot.inputs["Value"])
links.new(map_rot.outputs["Result"], bsdf.inputs["Anisotropic Rotation"])

# --- Concentric Wave Texture ---
wave = nodes.new(type="ShaderNodeTexWave")
wave.location = (-550, -50)
wave.wave_type = "RINGS"
wave.rings_direction = "Z"
wave.wave_profile = "SIN"
wave.inputs["Scale"].default_value = 35.0
wave.inputs["Distortion"].default_value = 0.6
wave.inputs["Detail"].default_value = 2.0
wave.inputs["Detail Scale"].default_value = 2.0
links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

# --- Fine Noise Texture ---
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-550, -320)
noise.inputs["Scale"].default_value = 160.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

# Combine Wave and Noise
mix_val = nodes.new(type="ShaderNodeMix")
mix_val.data_type = "FLOAT"
mix_val.location = (-250, -150)
mix_val.inputs["Factor"].default_value = 0.25
links.new(wave.outputs["Fac"], mix_val.inputs["A"])
links.new(noise.outputs["Fac"], mix_val.inputs["B"])

# --- Roughness Mapping (0.12 - 0.28) ---
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (50, -50)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.12
map_rough.inputs["To Max"].default_value = 0.28
links.new(mix_val.outputs["Result"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# --- Micro-Bump ---
bump = nodes.new(type="ShaderNodeBump")
bump.location = (250, -250)
bump.inputs["Strength"].default_value = 0.1
bump.inputs["Distance"].default_value = 0.003
links.new(mix_val.outputs["Result"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
