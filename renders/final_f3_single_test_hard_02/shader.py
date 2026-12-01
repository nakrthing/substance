import bpy

# Create or replace material
mat_name = "GlacierIceShattered"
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
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (900, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.31
bsdf.inputs["Transmission Weight"].default_value = 0.88
bsdf.inputs["Subsurface Weight"].default_value = 0.3
bsdf.inputs["Subsurface Scale"].default_value = 0.06
links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Coordinates
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-800, 0)

mapping = nodes.new(type="ShaderNodeMapping")
mapping.location = (-600, 0)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Noise distortion for Voronoi fractures
noise_warp = nodes.new(type="ShaderNodeTexNoise")
noise_warp.location = (-400, 260)
noise_warp.inputs["Scale"].default_value = 4.0
noise_warp.inputs["Detail"].default_value = 6.0
noise_warp.inputs["Roughness"].default_value = 0.55
links.new(mapping.outputs["Vector"], noise_warp.inputs["Vector"])

mix_vec = nodes.new(type="ShaderNodeMix")
mix_vec.data_type = "VECTOR"
mix_vec.location = (-200, 220)
mix_vec.inputs["Factor"].default_value = 0.1
links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
links.new(noise_warp.outputs["Color"], mix_vec.inputs["B"])

# Voronoi Distance to Edge for sharp internal fracture lines
voronoi = nodes.new(type="ShaderNodeTexVoronoi")
voronoi.location = (0, 220)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 5.0
voronoi.inputs["Randomness"].default_value = 1.0
links.new(mix_vec.outputs["Result"], voronoi.inputs["Vector"])

# Fracture ColorRamp (sharp bright white cracks on luminous glacier blue-white)
ramp_fracture = nodes.new(type="ShaderNodeValToRGB")
ramp_fracture.location = (220, 220)
cr_f = ramp_fracture.color_ramp
cr_f.elements[0].position = 0.0
cr_f.elements[0].color = (0.98, 0.99, 1.0, 1.0)
cr_f.elements[1].position = 0.018
cr_f.elements[1].color = (0.58, 0.85, 0.98, 1.0)
e_deep = cr_f.elements.new(0.18)
e_deep.color = (0.34, 0.68, 0.92, 1.0)
links.new(voronoi.outputs["Distance"], ramp_fracture.inputs["Fac"])
links.new(ramp_fracture.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle Noise for frost roughness variation (0.04 - 0.32)
noise_frost = nodes.new(type="ShaderNodeTexNoise")
noise_frost.location = (-200, -120)
noise_frost.inputs["Scale"].default_value = 16.0
noise_frost.inputs["Detail"].default_value = 8.0
noise_frost.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise_frost.inputs["Vector"])

ramp_rough = nodes.new(type="ShaderNodeValToRGB")
ramp_rough.location = (120, -120)
cr_r = ramp_rough.color_ramp
cr_r.elements[0].position = 0.3
cr_r.elements[0].color = (0.04, 0.04, 0.04, 1.0)
cr_r.elements[1].position = 0.75
cr_r.elements[1].color = (0.32, 0.32, 0.32, 1.0)
links.new(noise_frost.outputs["Fac"], ramp_rough.inputs["Fac"])
links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])

# Icy Bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (350, -240)
bump.inputs["Strength"].default_value = 0.2
bump.inputs["Distance"].default_value = 0.015
links.new(noise_frost.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
