import bpy

# Create material
mat = bpy.data.materials.new(name="VictorianCastIronGate")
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
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture Coordinates (Object)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# ---------------------------------------------------------
# 1. Edge-Wear Mask (Worn Silver Edges strictly on sharp edges)
# ---------------------------------------------------------
geom = nodes.new("ShaderNodeNewGeometry")
geom.location = (-800, 450)

noise_edge = nodes.new("ShaderNodeTexNoise")
noise_edge.location = (-800, 250)
noise_edge.inputs["Scale"].default_value = 14.0
noise_edge.inputs["Detail"].default_value = 8.0
noise_edge.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_edge.inputs["Vector"])

# Subtle noise modulation so smooth surfaces (~0.5 Pointiness) stay clean
noise_edge_scale = nodes.new("ShaderNodeMath")
noise_edge_scale.operation = "MULTIPLY"
noise_edge_scale.location = (-680, 220)
noise_edge_scale.inputs[1].default_value = 0.05
links.new(noise_edge.outputs["Fac"], noise_edge_scale.inputs[0])

edge_mix = nodes.new("ShaderNodeMath")
edge_mix.operation = "MULTIPLY_ADD"
edge_mix.location = (-550, 380)
edge_mix.inputs[1].default_value = 1.0
links.new(geom.outputs["Pointiness"], edge_mix.inputs[0])
links.new(noise_edge_scale.outputs["Value"], edge_mix.inputs[2])

edge_ramp = nodes.new("ShaderNodeValToRGB")
edge_ramp.location = (-350, 380)
edge_ramp.color_ramp.elements[0].position = 0.57
edge_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
edge_ramp.color_ramp.elements[1].position = 0.63
edge_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(edge_mix.outputs["Value"], edge_ramp.inputs["Fac"])

# ---------------------------------------------------------
# 2. Crevice Mask (Dark Rust Blooms in Recessed Crevices)
# ---------------------------------------------------------
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-800, -100)
ao.samples = 16
ao.inputs["Distance"].default_value = 0.25

# Invert AO so crevices = 1.0
ao_inv = nodes.new("ShaderNodeMath")
ao_inv.operation = "SUBTRACT"
ao_inv.location = (-600, -100)
ao_inv.inputs[0].default_value = 1.0
links.new(ao.outputs["AO"], ao_inv.inputs[1])

noise_rust = nodes.new("ShaderNodeTexNoise")
noise_rust.location = (-800, -300)
noise_rust.inputs["Scale"].default_value = 8.0
noise_rust.inputs["Detail"].default_value = 10.0
noise_rust.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], noise_rust.inputs["Vector"])

rust_mult = nodes.new("ShaderNodeMath")
rust_mult.operation = "MULTIPLY"
rust_mult.location = (-450, -180)
links.new(ao_inv.outputs["Value"], rust_mult.inputs[0])
links.new(noise_rust.outputs["Fac"], rust_mult.inputs[1])

rust_ramp = nodes.new("ShaderNodeValToRGB")
rust_ramp.location = (-250, -180)
rust_ramp.color_ramp.elements[0].position = 0.12
rust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
rust_ramp.color_ramp.elements[1].position = 0.28
rust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(rust_mult.outputs["Value"], rust_ramp.inputs["Fac"])

# ---------------------------------------------------------
# 3. Base Color Layering (Forest Green -> Worn Silver -> Dark Rust)
# ---------------------------------------------------------
mix_paint_silver = nodes.new("ShaderNodeMix")
mix_paint_silver.data_type = "RGBA"
mix_paint_silver.location = (50, 300)
mix_paint_silver.inputs[6].default_value = (0.025, 0.12, 0.045, 1.0)  # Forest Green
mix_paint_silver.inputs[7].default_value = (0.45, 0.47, 0.49, 1.0)   # Worn Silver
links.new(edge_ramp.outputs["Color"], mix_paint_silver.inputs[0])

mix_final_color = nodes.new("ShaderNodeMix")
mix_final_color.data_type = "RGBA"
mix_final_color.location = (300, 200)
mix_final_color.inputs[7].default_value = (0.14, 0.035, 0.012, 1.0)  # Dark Rust
links.new(rust_ramp.outputs["Color"], mix_final_color.inputs[0])
links.new(mix_paint_silver.outputs[2], mix_final_color.inputs[6])
links.new(mix_final_color.outputs[2], bsdf.inputs["Base Color"])

# ---------------------------------------------------------
# 4. Metallic & Roughness Layering
# ---------------------------------------------------------
metal_paint_silver = nodes.new("ShaderNodeMix")
metal_paint_silver.data_type = "FLOAT"
metal_paint_silver.location = (50, 50)
metal_paint_silver.inputs[2].default_value = 0.0
metal_paint_silver.inputs[3].default_value = 1.0
links.new(edge_ramp.outputs["Color"], metal_paint_silver.inputs[0])

metal_final = nodes.new("ShaderNodeMix")
metal_final.data_type = "FLOAT"
metal_final.location = (300, 50)
metal_final.inputs[3].default_value = 0.0  # Rust is non-metallic
links.new(rust_ramp.outputs["Color"], metal_final.inputs[0])
links.new(metal_paint_silver.outputs[0], metal_final.inputs[2])
links.new(metal_final.outputs[0], bsdf.inputs["Metallic"])

rough_paint_silver = nodes.new("ShaderNodeMix")
rough_paint_silver.data_type = "FLOAT"
rough_paint_silver.location = (50, -100)
rough_paint_silver.inputs[2].default_value = 0.30
rough_paint_silver.inputs[3].default_value = 0.35
links.new(edge_ramp.outputs["Color"], rough_paint_silver.inputs[0])

rough_final = nodes.new("ShaderNodeMix")
rough_final.data_type = "FLOAT"
rough_final.location = (300, -100)
rough_final.inputs[3].default_value = 0.90  # Chalky Rust
links.new(rust_ramp.outputs["Color"], rough_final.inputs[0])
links.new(rough_paint_silver.outputs[0], rough_final.inputs[2])
links.new(rough_final.outputs[0], bsdf.inputs["Roughness"])

# ---------------------------------------------------------
# 5. Granular Pitted Voronoi Micro-Bump (Cast-Iron Texture)
# ---------------------------------------------------------
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-400, -450)
voronoi.inputs["Scale"].default_value = 95.0
links.new(tex_coord.outputs["Object"], voronoi.inputs["Vector"])

voronoi_ramp = nodes.new("ShaderNodeValToRGB")
voronoi_ramp.location = (-150, -450)
voronoi_ramp.color_ramp.elements[0].position = 0.0
voronoi_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
voronoi_ramp.color_ramp.elements[1].position = 0.35
voronoi_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(voronoi.outputs["Distance"], voronoi_ramp.inputs["Fac"])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -350)
bump.inputs["Strength"].default_value = 0.45
bump.inputs["Distance"].default_value = 0.012
links.new(voronoi_ramp.outputs["Color"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
