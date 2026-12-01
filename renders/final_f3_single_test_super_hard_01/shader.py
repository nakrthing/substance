import bpy

# Create or get material
mat_name = "Victorian_CastIron_Gate"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new("ShaderNodeOutputMaterial")
output.location = (1100, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (800, 0)
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-1000, 0)

# Geometry Pointiness for worn silver edges
geom = nodes.new("ShaderNodeNewGeometry")
geom.location = (-800, 450)

# Ambient Occlusion for recessed rust crevices
ao = nodes.new("ShaderNodeAmbientOcclusion")
ao.location = (-800, 200)
ao.samples = 16
ao.only_local = True
ao.inputs["Distance"].default_value = 0.10

# Noise for organic breakup of edge wear and rust blooms
noise_mask = nodes.new("ShaderNodeTexNoise")
noise_mask.location = (-800, -50)
noise_mask.inputs["Scale"].default_value = 12.0
noise_mask.inputs["Detail"].default_value = 8.0
noise_mask.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise_mask.inputs["Vector"])

# Fine Noise for paint/rust micro-variation
noise_fine = nodes.new("ShaderNodeTexNoise")
noise_fine.location = (-800, -300)
noise_fine.inputs["Scale"].default_value = 35.0
noise_fine.inputs["Detail"].default_value = 10.0
noise_fine.inputs["Roughness"].default_value = 0.7
links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])

# Voronoi for granular pitted cast-iron micro-bump
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-800, -550)
voronoi.feature = 'F1'
voronoi.inputs["Scale"].default_value = 140.0
links.new(tex_coord.outputs["Object"], voronoi.inputs["Vector"])

# --- 1. Worn Silver Edge Mask (Pointiness thresholded * Noise) ---
ramp_pointiness = nodes.new("ShaderNodeValToRGB")
ramp_pointiness.location = (-550, 450)
ramp_pointiness.color_ramp.elements[0].position = 0.515
ramp_pointiness.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_pointiness.color_ramp.elements[1].position = 0.57
ramp_pointiness.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(geom.outputs["Pointiness"], ramp_pointiness.inputs["Fac"])

mult_edge = nodes.new("ShaderNodeMix")
mult_edge.data_type = 'FLOAT'
mult_edge.blend_type = 'MULTIPLY'
mult_edge.location = (-350, 400)
mult_edge.inputs["Factor"].default_value = 1.0
links.new(ramp_pointiness.outputs["Color"], mult_edge.inputs["A"])
links.new(noise_mask.outputs["Fac"], mult_edge.inputs["B"])

ramp_edge = nodes.new("ShaderNodeValToRGB")
ramp_edge.location = (-150, 400)
ramp_edge.color_ramp.elements[0].position = 0.22
ramp_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_edge.color_ramp.elements[1].position = 0.50
ramp_edge.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(mult_edge.outputs["Result"], ramp_edge.inputs["Fac"])

# --- 2. Recessed Rust Crevice Mask (AO + Noise) ---
# Invert AO so crevices are 1.0, exposed areas are 0.0
invert_ao = nodes.new("ShaderNodeInvert")
invert_ao.location = (-550, 180)
links.new(ao.outputs["AO"], invert_ao.inputs["Color"])

# Multiply inverted AO with Noise for organic rust blooms
mult_rust = nodes.new("ShaderNodeMix")
mult_rust.data_type = 'FLOAT'
mult_rust.blend_type = 'MULTIPLY'
mult_rust.location = (-350, 150)
mult_rust.inputs["Factor"].default_value = 1.0
links.new(invert_ao.outputs["Color"], mult_rust.inputs["A"])
links.new(noise_mask.outputs["Fac"], mult_rust.inputs["B"])

ramp_rust = nodes.new("ShaderNodeValToRGB")
ramp_rust.location = (-150, 150)
ramp_rust.color_ramp.elements[0].position = 0.25
ramp_rust.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
ramp_rust.color_ramp.elements[1].position = 0.52
ramp_rust.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
links.new(mult_rust.outputs["Result"], ramp_rust.inputs["Fac"])

# --- 3. Base Colors ---
# Forest green paint with subtle variation
ramp_green = nodes.new("ShaderNodeValToRGB")
ramp_green.location = (-250, -100)
ramp_green.color_ramp.elements[0].position = 0.25
ramp_green.color_ramp.elements[0].color = (0.015, 0.09, 0.035, 1.0)   # Deep forest green
ramp_green.color_ramp.elements[1].position = 0.75
ramp_green.color_ramp.elements[1].color = (0.035, 0.16, 0.06, 1.0)    # Slightly lighter green
links.new(noise_fine.outputs["Fac"], ramp_green.inputs["Fac"])

# Dark rust color variation
ramp_rust_col = nodes.new("ShaderNodeValToRGB")
ramp_rust_col.location = (-250, -320)
ramp_rust_col.color_ramp.elements[0].position = 0.2
ramp_rust_col.color_ramp.elements[0].color = (0.09, 0.025, 0.01, 1.0)   # Dark oxide rust
ramp_rust_col.color_ramp.elements[1].position = 0.8
ramp_rust_col.color_ramp.elements[1].color = (0.24, 0.075, 0.02, 1.0)   # Warm rust bloom
links.new(noise_fine.outputs["Fac"], ramp_rust_col.inputs["Fac"])

# Mix Green Paint -> Dark Rust (using rust mask)
mix_paint_rust = nodes.new("ShaderNodeMix")
mix_paint_rust.data_type = 'RGBA'
mix_paint_rust.location = (150, 100)
links.new(ramp_rust.outputs["Color"], mix_paint_rust.inputs["Factor"])
links.new(ramp_green.outputs["Color"], mix_paint_rust.inputs["A"])
links.new(ramp_rust_col.outputs["Color"], mix_paint_rust.inputs["B"])

# Mix (Paint+Rust) -> Worn Silver Metal (using edge mask)
mix_final_col = nodes.new("ShaderNodeMix")
mix_final_col.data_type = 'RGBA'
mix_final_col.location = (400, 200)
mix_final_col.inputs["B"].default_value = (0.65, 0.67, 0.70, 1.0)  # Worn cast-iron silver
links.new(ramp_edge.outputs["Color"], mix_final_col.inputs["Factor"])
links.new(mix_paint_rust.outputs["Result"], mix_final_col.inputs["A"])
links.new(mix_final_col.outputs["Result"], bsdf.inputs["Base Color"])

# --- 4. Metallic (0 for paint/rust, 1 for worn silver edges) ---
links.new(ramp_edge.outputs["Color"], bsdf.inputs["Metallic"])

# --- 5. Roughness (Glossy paint ~0.20, Chalky rust ~0.88, Worn silver ~0.30) ---
mix_rough_rust = nodes.new("ShaderNodeMix")
mix_rough_rust.data_type = 'FLOAT'
mix_rough_rust.location = (150, -150)
mix_rough_rust.inputs["A"].default_value = 0.20  # Glossy forest green paint
mix_rough_rust.inputs["B"].default_value = 0.88  # Rough chalky rust
links.new(ramp_rust.outputs["Color"], mix_rough_rust.inputs["Factor"])

mix_rough_final = nodes.new("ShaderNodeMix")
mix_rough_final.data_type = 'FLOAT'
mix_rough_final.location = (400, -150)
mix_rough_final.inputs["B"].default_value = 0.30  # Worn silver metal
links.new(ramp_edge.outputs["Color"], mix_rough_final.inputs["Factor"])
links.new(mix_rough_rust.outputs["Result"], mix_rough_final.inputs["A"])
links.new(mix_rough_final.outputs["Result"], bsdf.inputs["Roughness"])

# --- 6. Granular Pitted Voronoi Micro-Bump ---
bump = nodes.new("ShaderNodeBump")
bump.location = (500, -400)
bump.invert = True  # Pitted inward
bump.inputs["Strength"].default_value = 0.35
bump.inputs["Distance"].default_value = 0.008
links.new(voronoi.outputs["Distance"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
