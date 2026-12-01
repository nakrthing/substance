import bpy

# Ensure we have a clean material
mat_name = "GlacierIce"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (900, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (600, 0)
bsdf.inputs["IOR"].default_value = 1.31
bsdf.inputs["Transmission Weight"].default_value = 0.85
bsdf.inputs["Subsurface Weight"].default_value = 0.2
bsdf.inputs["Subsurface Scale"].default_value = 0.05
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Coordinates & Mapping
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-900, 0)

mapping = nodes.new("ShaderNodeMapping")
mapping.location = (-700, 0)
mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

# Voronoi Texture (Distance to Edge) for sharp internal fracture lines
voronoi = nodes.new("ShaderNodeTexVoronoi")
voronoi.location = (-450, 250)
voronoi.feature = "DISTANCE_TO_EDGE"
voronoi.inputs["Scale"].default_value = 3.5
voronoi.inputs["Randomness"].default_value = 0.85
links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])

# Tight ColorRamp to isolate sharp fracture lines (Distance near 0 -> 1.0 white)
ramp_fracture = nodes.new("ShaderNodeValToRGB")
ramp_fracture.location = (-200, 250)
ramp_fracture.color_ramp.elements[0].position = 0.0
ramp_fracture.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
ramp_fracture.color_ramp.elements[1].position = 0.085
ramp_fracture.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
links.new(voronoi.outputs["Distance"], ramp_fracture.inputs["Fac"])

# Noise Texture for frost roughness variation & surface relief
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-450, -150)
noise.inputs["Scale"].default_value = 12.0
noise.inputs["Detail"].default_value = 8.0
noise.inputs["Roughness"].default_value = 0.65
links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

# Base Color: Bright glacier-blue mixed with bright-white frost/cracks
mix_color = nodes.new("ShaderNodeMix")
mix_color.location = (250, 250)
mix_color.data_type = "RGBA"
mix_color.inputs["A"].default_value = (0.42, 0.78, 0.98, 1.0)  # Bright glacier blue
mix_color.inputs["B"].default_value = (0.96, 0.99, 1.0, 1.0)   # Bright white frost/cracks
links.new(ramp_fracture.outputs["Color"], mix_color.inputs["Factor"])
links.new(mix_color.outputs["Result"], bsdf.inputs["Base Color"])

# Roughness: Subtle Noise variation mapped to 0.05 - 0.35
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (250, -50)
map_rough.inputs["From Min"].default_value = 0.25
map_rough.inputs["From Max"].default_value = 0.75
map_rough.inputs["To Min"].default_value = 0.05
map_rough.inputs["To Max"].default_value = 0.35
links.new(noise.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Combine Noise + Voronoi fractures for icy Bump
math_bump = nodes.new("ShaderNodeMath")
math_bump.location = (50, -250)
math_bump.operation = "ADD"
links.new(noise.outputs["Fac"], math_bump.inputs[0])
links.new(ramp_fracture.outputs["Color"], math_bump.inputs[1])

bump = nodes.new("ShaderNodeBump")
bump.location = (300, -250)
bump.inputs["Strength"].default_value = 0.35
bump.inputs["Distance"].default_value = 0.02
links.new(math_bump.outputs["Value"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
