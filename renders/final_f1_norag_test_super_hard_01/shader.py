import bpy

# Create or reuse material
mat_name = "Victorian_CastIron_Green"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output and Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (1200, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (850, 0)
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1200, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-1000, 0)
mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# --- 1. Worn Silver Edges (Geometry Pointiness + centered Noise) ---
geom = nodes.new("ShaderNodeNewGeometry")
geom.location = (-1000, 400)

edge_noise = nodes.new("ShaderNodeTexNoise")
edge_noise.location = (-950, 220)
edge_noise.inputs["Scale"].default_value = 16.0
edge_noise.inputs["Detail"].default_value = 8.0
edge_noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], edge_noise.inputs["Vector"])

# Center noise around 0 (-0.5 to +0.5) so it doesn't shift flat surfaces into the edge ramp
edge_noise_center = nodes.new("ShaderNodeMath")
edge_noise_center.operation = "SUBTRACT"
edge_noise_center.location = (-760, 220)
edge_noise_center.inputs[1].default_value = 0.5
links.new(edge_noise.outputs["Fac"], edge_noise_center.inputs[0])

edge_noise_scale = nodes.new("ShaderNodeMath")
edge_noise_scale.operation = "MULTIPLY"
edge_noise_scale.location = (-580, 220)
edge_noise_scale.inputs[1].default_value = 0.045
links.new(edge_noise_center.outputs["Value"], edge_noise_scale.inputs[0])

edge_mix = nodes.new("ShaderNodeMath")
edge_mix.operation = "ADD"
edge_mix.location = (-400, 360)
links.new(geom.outputs["Pointiness"], edge_mix.inputs[0])
links.new(edge_noise_scale.outputs["Value"], edge_mix.inputs[1])

# Tightened ramp confined to sharp convex edges
edge_ramp = nodes.new("ShaderNodeValToRGB")
edge_ramp.location = (-200, 360)
edge_ramp.color_ramp.elements[0].position = 0.565
edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
edge_ramp.color_ramp.elements[1].position = 0.605
edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(edge_mix.outputs["Value"], edge_ramp.inputs["Fac"])

# --- 2. Dark Rust Blooms in Recessed Crevices (AO + Noise) ---
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-1000, -180)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.35

# Invert AO so crevices = 1.0, exposed = 0.0
ao_inv = nodes.new("ShaderNodeMath")
ao_inv.operation = "SUBTRACT"
ao_inv.location = (-780, -180)
ao_inv.inputs[0].default_value = 1.0
links.new(ao.outputs["AO"], ao_inv.inputs[1])

rust_noise = nodes.new("ShaderNodeTexNoise")
rust_noise.location = (-800, -360)
rust_noise.inputs["Scale"].default_value = 9.0
rust_noise.inputs["Detail"].default_value = 10.0
rust_noise.inputs["Roughness"].default_value = 0.72
links.new(mapping.outputs["Vector"], rust_noise.inputs["Vector"])

# Combine crevice mask with noise for bloomy rust patches
rust_mul = nodes.new("ShaderNodeMath")
rust_mul.operation = "MULTIPLY"
rust_mul.location = (-560, -240)
links.new(ao_inv.outputs["Value"], rust_mul.inputs[0])
links.new(rust_noise.outputs["Fac"], rust_mul.inputs[1])

rust_ramp = nodes.new("ShaderNodeValToRGB")
rust_ramp.location = (-360, -240)
rust_ramp.color_ramp.elements[0].position = 0.12
rust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
rust_ramp.color_ramp.elements[1].position = 0.34
rust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(rust_mul.outputs["Value"], rust_ramp.inputs["Fac"])

# --- 3. Base Colors (Forest Green Paint, Dark Rust, Bare Silver) ---
paint_noise = nodes.new("ShaderNodeTexNoise")
paint_noise.location = (-600, 40)
paint_noise.inputs["Scale"].default_value = 6.0
paint_noise.inputs["Detail"].default_value = 4.0
links.new(mapping.outputs["Vector"], paint_noise.inputs["Vector"])

paint_ramp = nodes.new("ShaderNodeValToRGB")
paint_ramp.location = (-360, 40)
paint_ramp.color_ramp.elements[0].position = 0.25
paint_ramp.color_ramp.elements[0].color = (0.015, 0.075, 0.032, 1.0)  # Deep forest green
paint_ramp.color_ramp.elements[1].position = 0.75
paint_ramp.color_ramp.elements[1].color = (0.032, 0.125, 0.052, 1.0)  # Rich Victorian green
links.new(paint_noise.outputs["Fac"], paint_ramp.inputs["Fac"])

# Rust color variation
rust_col_ramp = nodes.new("ShaderNodeValToRGB")
rust_col_ramp.location = (-100, -240)
rust_col_ramp.color_ramp.elements[0].position = 0.2
rust_col_ramp.color_ramp.elements[0].color = (0.085, 0.022, 0.008, 1.0)  # Dark iron oxide
rust_col_ramp.color_ramp.elements[1].position = 0.8
rust_col_ramp.color_ramp.elements[1].color = (0.24, 0.065, 0.018, 1.0)   # Warm rust bloom
links.new(rust_noise.outputs["Fac"], rust_col_ramp.inputs["Fac"])

# Layer 1: Paint + Rust
mix_paint_rust = nodes.new("ShaderNodeMix")
mix_paint_rust.data_type = "RGBA"
mix_paint_rust.location = (200, 60)
links.new(rust_ramp.outputs["Color"], mix_paint_rust.inputs["Factor"])
links.new(paint_ramp.outputs["Color"], mix_paint_rust.inputs["A"])
links.new(rust_col_ramp.outputs["Color"], mix_paint_rust.inputs["B"])

# Layer 2: (Paint/Rust) + Worn Silver Edges
mix_final_col = nodes.new("ShaderNodeMix")
mix_final_col.data_type = "RGBA"
mix_final_col.location = (450, 120)
mix_final_col.inputs["B"].default_value = (0.62, 0.64, 0.66, 1.0)  # Bare cast-iron silver
links.new(edge_ramp.outputs["Color"], mix_final_col.inputs["Factor"])
links.new(mix_paint_rust.outputs["Result"], mix_final_col.inputs["A"])
links.new(mix_final_col.outputs["Result"], bsdf.inputs["Base Color"])

# --- 4. Metallic (1.0 on worn silver edges, 0.0 on paint/rust) ---
links.new(edge_ramp.outputs["Color"], bsdf.inputs["Metallic"])

# --- 5. Contrasting Roughness (Glossy Paint ~0.20, Rough Chalky Rust ~0.88, Silver ~0.28) ---
mix_rough_paint_rust = nodes.new("ShaderNodeMix")
mix_rough_paint_rust.data_type = "FLOAT"
mix_rough_paint_rust.location = (200, -140)
mix_rough_paint_rust.inputs["A"].default_value = 0.20  # Glossy enamel paint
mix_rough_paint_rust.inputs["B"].default_value = 0.88  # Rough chalky rust
links.new(rust_ramp.outputs["Color"], mix_rough_paint_rust.inputs["Factor"])

mix_rough_final = nodes.new("ShaderNodeMix")
mix_rough_final.data_type = "FLOAT"
mix_rough_final.location = (450, -100)
mix_rough_final.inputs["B"].default_value = 0.28  # Worn bare metal
links.new(edge_ramp.outputs["Color"], mix_rough_final.inputs["Factor"])
links.new(mix_rough_paint_rust.outputs["Result"], mix_rough_final.inputs["A"])
links.new(mix_rough_final.outputs["Result"], bsdf.inputs["Roughness"])

# --- 6. Granular Pitted Voronoi Micro-Bump ---
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-360, -520)
voronoi.inputs["Scale"].default_value = 75.0
links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])

# Sharp pitted cast-iron pores
voronoi_ramp = nodes.new("ShaderNodeValToRGB")
voronoi_ramp.location = (-120, -520)
voronoi_ramp.color_ramp.elements[0].position = 0.0
voronoi_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
voronoi_ramp.color_ramp.elements[1].position = 0.38
voronoi_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs["Distance"], voronoi_ramp.inputs["Fac"])

# Add subtle rust micro-grain
bump_mix = nodes.new("ShaderNodeMath")
bump_mix.operation = "ADD"
bump_mix.location = (150, -480)
links.new(voronoi_ramp.outputs["Color"], bump_mix.inputs[0])

rust_bump_scale = nodes.new("ShaderNodeMath")
rust_bump_scale.operation = "MULTIPLY"
rust_bump_scale.location = (-100, -380)
rust_bump_scale.inputs[1].default_value = 0.45
links.new(rust_ramp.outputs["Color"], rust_bump_scale.inputs[0])
links.new(rust_bump_scale.outputs["Value"], bump_mix.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (450, -380)
bump.inputs["Strength"].default_value = 0.55
bump.inputs["Distance"].default_value = 0.015
links.new(bump_mix.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
