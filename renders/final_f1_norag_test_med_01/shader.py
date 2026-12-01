import bpy

# Get target object
obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise ValueError("Object 'ShaderBall' not found in bpy.data.objects")

# Create or reuse material
mat_name = "VinylCheckerboard"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (700, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (400, 0)
bsdf.inputs["IOR"].default_value = 1.5
bsdf.inputs["Coat Weight"].default_value = 0.15
bsdf.inputs["Coat Roughness"].default_value = 0.12
links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

# Texture Coordinates & Mapping (UV coordinates to prevent 3D warping)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (6.0, 6.0, 1.0)
links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

# Checker Texture (Classic Black & Cream, 1x1 per mapped tile)
checker = nodes.new(type="ShaderNodeTexChecker")
checker.location = (-350, 250)
checker.inputs["Scale"].default_value = 1.0
checker.inputs["Color1"].default_value = (0.85, 0.80, 0.68, 1.0)  # Cream
checker.inputs["Color2"].default_value = (0.025, 0.025, 0.028, 1.0)  # Classic black
links.new(mapping.outputs["Vector"], checker.inputs["Vector"])

# Tile Seams / Grout Mask from UV
sep_xyz = nodes.new(type="ShaderNodeSeparateXYZ")
sep_xyz.location = (-500, -100)
links.new(mapping.outputs["Vector"], sep_xyz.inputs["Vector"])

ping_x = nodes.new(type="ShaderNodeMath")
ping_x.operation = "PINGPONG"
ping_x.location = (-320, -50)
ping_x.inputs[1].default_value = 0.5
links.new(sep_xyz.outputs["X"], ping_x.inputs[0])

ping_y = nodes.new(type="ShaderNodeMath")
ping_y.operation = "PINGPONG"
ping_y.location = (-320, -200)
ping_y.inputs[1].default_value = 0.5
links.new(sep_xyz.outputs["Y"], ping_y.inputs[0])

edge_dist = nodes.new(type="ShaderNodeMath")
edge_dist.operation = "MINIMUM"
edge_dist.location = (-140, -120)
links.new(ping_x.outputs["Value"], edge_dist.inputs[0])
links.new(ping_y.outputs["Value"], edge_dist.inputs[1])

grout_mask = nodes.new(type="ShaderNodeMapRange")
grout_mask.location = (40, -120)
grout_mask.inputs["From Min"].default_value = 0.012
grout_mask.inputs["From Max"].default_value = 0.025
grout_mask.inputs["To Min"].default_value = 0.0  # 0 = grout seam
grout_mask.inputs["To Max"].default_value = 1.0  # 1 = tile surface
links.new(edge_dist.outputs["Value"], grout_mask.inputs["Value"])

# Mix Tile Color with Grout Color
mix_color = nodes.new(type="ShaderNodeMix")
mix_color.data_type = "RGBA"
mix_color.location = (180, 200)
mix_color.inputs["A"].default_value = (0.12, 0.11, 0.10, 1.0)  # Dark warm gray grout
links.new(grout_mask.outputs["Result"], mix_color.inputs["Factor"])
links.new(checker.outputs["Color"], mix_color.inputs["B"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Noise Texture for subtle vinyl surface variation
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, -380)
noise.inputs["Scale"].default_value = 12.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.6
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Map Noise to Roughness (subtle specular sheen on tiles)
rough_map = nodes.new(type="ShaderNodeMapRange")
rough_map.location = (-100, -320)
rough_map.inputs["From Min"].default_value = 0.3
rough_map.inputs["From Max"].default_value = 0.7
rough_map.inputs["To Min"].default_value = 0.18
rough_map.inputs["To Max"].default_value = 0.30
links.new(noise.outputs["Fac"], rough_map.inputs["Value"])

# Roughness: matte grout (0.75) vs glossy vinyl tile
mix_rough = nodes.new(type="ShaderNodeMix")
mix_rough.data_type = "FLOAT"
mix_rough.location = (180, -150)
mix_rough.inputs["A"].default_value = 0.75
links.new(grout_mask.outputs["Result"], mix_rough.inputs["Factor"])
links.new(rough_map.outputs["Result"], mix_rough.inputs["B"])
links.new(mix_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Combine subtle vinyl noise and recessed grout seams for Bump
noise_scale = nodes.new(type="ShaderNodeMath")
noise_scale.operation = "MULTIPLY"
noise_scale.location = (-100, -500)
noise_scale.inputs[1].default_value = 0.15
links.new(noise.outputs["Fac"], noise_scale.inputs[0])

bump_height = nodes.new(type="ShaderNodeMath")
bump_height.operation = "ADD"
bump_height.location = (80, -420)
links.new(grout_mask.outputs["Result"], bump_height.inputs[0])
links.new(noise_scale.outputs["Value"], bump_height.inputs[1])

bump = nodes.new(type="ShaderNodeBump")
bump.location = (220, -380)
bump.inputs["Strength"].default_value = 0.15
bump.inputs["Distance"].default_value = 0.005
links.new(bump_height.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
