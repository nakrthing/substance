import bpy

# Clear existing material if any, or create new
mat_name = "Victorian_Cast_Iron_Gate"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()

nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Output and Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates (Object)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# --- 1. Micro-bump: Granular pitted Voronoi + fine Noise ---
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-700, -400)
voronoi.feature = "F1"
voronoi.inputs["Scale"].default_value = 65.0
voronoi.inputs["Randomness"].default_value = 1.0
links.new(tex_coord.outputs["Object"], voronoi.inputs["Vector"])

pit_ramp = nodes.new("ShaderNodeValToRGB")
pit_ramp.location = (-450, -400)
pit_ramp.color_ramp.elements[0].position = 0.0
pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pit_ramp.color_ramp.elements[1].position = 0.22
pit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs["Distance"], pit_ramp.inputs["Fac"])

fine_noise = nodes.new("ShaderNodeTexNoise")
fine_noise.location = (-700, -620)
fine_noise.inputs["Scale"].default_value = 95.0
fine_noise.inputs["Detail"].default_value = 8.0
fine_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], fine_noise.inputs["Vector"])

bump_mix = nodes.new("ShaderNodeMath")
bump_mix.location = (-200, -480)
bump_mix.operation = "MULTIPLY_ADD"
bump_mix.inputs[1].default_value = 0.75
links.new(pit_ramp.outputs["Color"], bump_mix.inputs[0])
links.new(fine_noise.outputs["Fac"], bump_mix.inputs[2])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -400)
bump.inputs["Strength"].default_value = 0.45
bump.inputs["Distance"].default_value = 0.008
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# --- 2. Worn Silver Edges: Strict Geometry Pointiness * Noise ---
geom = nodes.new("ShaderNodeNewGeometry")
geom.location = (-750, 380)

pointy_ramp = nodes.new("ShaderNodeValToRGB")
pointy_ramp.location = (-520, 380)
pointy_ramp.color_ramp.elements[0].position = 0.535
pointy_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
pointy_ramp.color_ramp.elements[1].position = 0.585
pointy_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(geom.outputs["Pointiness"], pointy_ramp.inputs["Fac"])

edge_noise = nodes.new("ShaderNodeTexNoise")
edge_noise.location = (-750, 180)
edge_noise.inputs["Scale"].default_value = 16.0
edge_noise.inputs["Detail"].default_value = 8.0
edge_noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], edge_noise.inputs["Vector"])

edge_noise_ramp = nodes.new("ShaderNodeValToRGB")
edge_noise_ramp.location = (-520, 180)
edge_noise_ramp.color_ramp.elements[0].position = 0.35
edge_noise_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
edge_noise_ramp.color_ramp.elements[1].position = 0.65
edge_noise_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(edge_noise.outputs["Fac"], edge_noise_ramp.inputs["Fac"])

edge_mask = nodes.new("ShaderNodeMath")
edge_mask.location = (-260, 280)
edge_mask.operation = "MULTIPLY"
links.new(pointy_ramp.outputs["Color"], edge_mask.inputs[0])
links.new(edge_noise_ramp.outputs["Color"], edge_mask.inputs[1])

# --- 3. Dark Rust Blooms in Crevices: Inverted AO + Noise ---
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-750, -50)
ao.samples = 16
ao.only_local = True
ao.inputs["Distance"].default_value = 0.25

ao_inv = nodes.new("ShaderNodeMath")
ao_inv.location = (-550, -50)
ao_inv.operation = "SUBTRACT"
ao_inv.inputs[0].default_value = 1.0
links.new(ao.outputs["AO"], ao_inv.inputs[1])

rust_noise = nodes.new("ShaderNodeTexNoise")
rust_noise.location = (-750, -220)
rust_noise.inputs["Scale"].default_value = 9.0
rust_noise.inputs["Detail"].default_value = 10.0
rust_noise.inputs["Roughness"].default_value = 0.72
links.new(tex_coord.outputs["Object"], rust_noise.inputs["Vector"])

rust_comb = nodes.new("ShaderNodeMath")
rust_comb.location = (-360, -100)
rust_comb.operation = "MULTIPLY"
links.new(ao_inv.outputs["Value"], rust_comb.inputs[0])
links.new(rust_noise.outputs["Fac"], rust_comb.inputs[1])

rust_ramp = nodes.new("ShaderNodeValToRGB")
rust_ramp.location = (-160, -100)
rust_ramp.color_ramp.elements[0].position = 0.14
rust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
rust_ramp.color_ramp.elements[1].position = 0.34
rust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(rust_comb.outputs["Value"], rust_ramp.inputs["Fac"])

# --- 4. Mix Base Color, Metallic, and Roughness ---
# Base Paint: Forest Green (0.015, 0.09, 0.035)
# Worn Silver: (0.48, 0.50, 0.53)
# Dark Rust: (0.12, 0.032, 0.010)

mix_col_edge = nodes.new("ShaderNodeMix")
mix_col_edge.location = (80, 280)
mix_col_edge.data_type = "RGBA"
mix_col_edge.inputs["A"].default_value = (0.015, 0.09, 0.035, 1.0)
mix_col_edge.inputs["B"].default_value = (0.48, 0.50, 0.53, 1.0)
links.new(edge_mask.outputs["Value"], mix_col_edge.inputs["Factor"])

mix_col_rust = nodes.new("ShaderNodeMix")
mix_col_rust.location = (320, 240)
mix_col_rust.data_type = "RGBA"
mix_col_rust.inputs["B"].default_value = (0.12, 0.032, 0.010, 1.0)
links.new(rust_ramp.outputs["Color"], mix_col_rust.inputs["Factor"])
links.new(mix_col_edge.outputs["Result"], mix_col_rust.inputs["A"])
links.new(mix_col_rust.outputs["Result"], bsdf.inputs["Base Color"])

# Metallic: Paint=0.0, Silver=1.0, Rust=0.0
mix_met_rust = nodes.new("ShaderNodeMix")
mix_met_rust.location = (320, 60)
mix_met_rust.data_type = "FLOAT"
mix_met_rust.inputs["B"].default_value = 0.0
links.new(rust_ramp.outputs["Color"], mix_met_rust.inputs["Factor"])
links.new(edge_mask.outputs["Value"], mix_met_rust.inputs["A"])
links.new(mix_met_rust.outputs["Result"], bsdf.inputs["Metallic"])

# Roughness: Glossy Paint=0.22, Worn Silver=0.35, Chalky Rust=0.88
mix_rough_edge = nodes.new("ShaderNodeMix")
mix_rough_edge.location = (80, -120)
mix_rough_edge.data_type = "FLOAT"
mix_rough_edge.inputs["A"].default_value = 0.22
mix_rough_edge.inputs["B"].default_value = 0.35
links.new(edge_mask.outputs["Value"], mix_rough_edge.inputs["Factor"])

mix_rough_rust = nodes.new("ShaderNodeMix")
mix_rough_rust.location = (320, -120)
mix_rough_rust.data_type = "FLOAT"
mix_rough_rust.inputs["B"].default_value = 0.88
links.new(rust_ramp.outputs["Color"], mix_rough_rust.inputs["Factor"])
links.new(mix_rough_edge.outputs["Result"], mix_rough_rust.inputs["A"])
links.new(mix_rough_rust.outputs["Result"], bsdf.inputs["Roughness"])

# Assign to ShaderBall
obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
