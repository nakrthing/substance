import bpy

# Get or create material
mat_name = "Checkerboard_Vinyl_Tiles"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Helper to add node
def add_node(node_type, location=(0, 0), label=None):
    n = nodes.new(node_type)
    n.location = location
    if label:
        n.label = label
    return n

# Output & Principled BSDF
out = add_node("ShaderNodeOutputMaterial", (800, 0))
bsdf = add_node("ShaderNodeBsdfPrincipled", (450, 0))
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Texture Coordinates
tex_coord = add_node("ShaderNodeTexCoord", (-1000, 0))

# Mapping / Scale for tiles
tile_scale = 4.5
vec_scale = add_node("ShaderNodeVectorMath", (-800, 0), "Tile Scale")
vec_scale.operation = 'SCALE'
vec_scale.inputs["Scale"].default_value = tile_scale
links.new(tex_coord.outputs["Object"], vec_scale.inputs[0])

# Checker Texture (Scale=1.0 because we already scaled the vector)
checker = add_node("ShaderNodeTexChecker", (-550, 200), "Checker Pattern")
checker.inputs["Scale"].default_value = 1.0
checker.inputs["Color1"].default_value = (0.80, 0.75, 0.62, 1.0)  # Classic Cream
checker.inputs["Color2"].default_value = (0.025, 0.025, 0.028, 1.0)  # Classic Black
links.new(vec_scale.outputs["Vector"], checker.inputs["Vector"])

# Subtle Noise for color variation (breaking up uniformity)
noise_color = add_node("ShaderNodeTexNoise", (-550, 450), "Color Variation Noise")
noise_color.inputs["Scale"].default_value = 8.0
noise_color.inputs["Detail"].default_value = 4.0
noise_color.inputs["Roughness"].default_value = 0.6
links.new(tex_coord.outputs["Object"], noise_color.inputs["Vector"])

mix_color_var = add_node("ShaderNodeMix", (-300, 300), "Subtle Color Variation")
mix_color_var.data_type = 'RGBA'
mix_color_var.blend_type = 'OVERLAY'
mix_color_var.inputs["Factor"].default_value = 0.07
links.new(checker.outputs["Color"], mix_color_var.inputs[6])
links.new(noise_color.outputs["Fac"], mix_color_var.inputs[7])

# Tile Seam Mask using SeparateXYZ + PingPong
sep_xyz = add_node("ShaderNodeSeparateXYZ", (-550, -150))
links.new(vec_scale.outputs["Vector"], sep_xyz.inputs["Vector"])

def make_edge_dist(axis_socket, y_pos, name):
    pp = add_node("ShaderNodeMath", (-350, y_pos), f"PingPong {name}")
    pp.operation = 'PINGPONG'
    pp.inputs[1].default_value = 0.5
    links.new(axis_socket, pp.inputs[0])
    return pp

pp_x = make_edge_dist(sep_xyz.outputs["X"], -100, "X")
pp_y = make_edge_dist(sep_xyz.outputs["Y"], -220, "Y")
pp_z = make_edge_dist(sep_xyz.outputs["Z"], -340, "Z")

min_xy = add_node("ShaderNodeMath", (-150, -160), "Min XY")
min_xy.operation = 'MINIMUM'
links.new(pp_x.outputs["Value"], min_xy.inputs[0])
links.new(pp_y.outputs["Value"], min_xy.inputs[1])

min_xyz = add_node("ShaderNodeMath", (0, -220), "Min XYZ")
min_xyz.operation = 'MINIMUM'
links.new(min_xy.outputs["Value"], min_xyz.inputs[0])
links.new(pp_z.outputs["Value"], min_xyz.inputs[1])

# Map Range for legible grout/seam (0 = seam, 1 = tile)
seam_mask = add_node("ShaderNodeMapRange", (180, -220), "Seam Mask")
seam_mask.clamp = True
seam_mask.inputs["From Min"].default_value = 0.015
seam_mask.inputs["From Max"].default_value = 0.035
seam_mask.inputs["To Min"].default_value = 0.0
seam_mask.inputs["To Max"].default_value = 1.0
links.new(min_xyz.outputs["Value"], seam_mask.inputs["Value"])

# Mix Base Color with Grout/Seam Color (medium-dark warm gray so it's visible on both black & cream)
mix_seam_col = add_node("ShaderNodeMix", (200, 220), "Seam Color Mix")
mix_seam_col.data_type = 'RGBA'
mix_seam_col.inputs[6].default_value = (0.12, 0.115, 0.105, 1.0)
links.new(seam_mask.outputs["Result"], mix_seam_col.inputs["Factor"])
links.new(mix_color_var.outputs[2], mix_seam_col.inputs[7])
links.new(mix_seam_col.outputs[2], bsdf.inputs["Base Color"])

# Micro-scuffing & Vinyl Grain Noise
noise_grain = add_node("ShaderNodeTexNoise", (-550, -520), "Vinyl Grain Noise")
noise_grain.inputs["Scale"].default_value = 45.0
noise_grain.inputs["Detail"].default_value = 6.0
noise_grain.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_grain.inputs["Vector"])

noise_wear = add_node("ShaderNodeTexNoise", (-550, -720), "Surface Wear Noise")
noise_wear.inputs["Scale"].default_value = 6.0
noise_wear.inputs["Detail"].default_value = 4.0
noise_wear.inputs["Roughness"].default_value = 0.55
links.new(tex_coord.outputs["Object"], noise_wear.inputs["Vector"])

mix_rough_noise = add_node("ShaderNodeMix", (-320, -580), "Combine Roughness Noise")
mix_rough_noise.data_type = 'FLOAT'
mix_rough_noise.inputs["Factor"].default_value = 0.55
links.new(noise_grain.outputs["Fac"], mix_rough_noise.inputs[2])
links.new(noise_wear.outputs["Fac"], mix_rough_noise.inputs[3])

# Roughness: 0.22 - 0.38 on tiles, 0.78 in grout seams
rough_map = add_node("ShaderNodeMapRange", (-120, -520), "Tile Roughness")
rough_map.clamp = True
rough_map.inputs["From Min"].default_value = 0.3
rough_map.inputs["From Max"].default_value = 0.7
rough_map.inputs["To Min"].default_value = 0.22
rough_map.inputs["To Max"].default_value = 0.38
links.new(mix_rough_noise.outputs[0], rough_map.inputs["Value"])

mix_rough = add_node("ShaderNodeMix", (200, -400), "Seam Roughness Mix")
mix_rough.data_type = 'FLOAT'
mix_rough.inputs[2].default_value = 0.78  # Grout roughness
links.new(seam_mask.outputs["Result"], mix_rough.inputs["Factor"])
links.new(rough_map.outputs["Result"], mix_rough.inputs[3])
links.new(mix_rough.outputs[0], bsdf.inputs["Roughness"])

# Dielectric & Subtle Specular Sheen (Coat masked out of grout seams)
bsdf.inputs["IOR"].default_value = 1.5
coat_weight_mul = add_node("ShaderNodeMath", (240, -100), "Coat Weight Mask")
coat_weight_mul.operation = 'MULTIPLY'
coat_weight_mul.inputs[1].default_value = 0.28
links.new(seam_mask.outputs["Result"], coat_weight_mul.inputs[0])
links.new(coat_weight_mul.outputs["Value"], bsdf.inputs["Coat Weight"])
bsdf.inputs["Coat Roughness"].default_value = 0.14

# Bump: Combine Seam Indentation + Subtle Vinyl Grain
bump_grain = add_node("ShaderNodeBump", (50, -680), "Vinyl Grain Bump")
bump_grain.inputs["Strength"].default_value = 0.10
bump_grain.inputs["Distance"].default_value = 0.002
links.new(noise_grain.outputs["Fac"], bump_grain.inputs["Height"])

bump_seam = add_node("ShaderNodeBump", (240, -680), "Seam Bump")
bump_seam.inputs["Strength"].default_value = 0.55
bump_seam.inputs["Distance"].default_value = 0.008
links.new(seam_mask.outputs["Result"], bump_seam.inputs["Height"])
links.new(bump_grain.outputs["Normal"], bump_seam.inputs["Normal"])
links.new(bump_seam.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
