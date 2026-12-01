import bpy

# Get or create material
mat_name = "ChampagneTitanium"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output & Principled BSDF
output = nodes.new(type="ShaderNodeOutputMaterial")
output.location = (400, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (100, 0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["IOR"].default_value = 1.5
if "Anisotropic" in bsdf.inputs:
    bsdf.inputs["Anisotropic"].default_value = 0.25

links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

# Texture coordinates (Object space for consistent scale)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-700, 0)

# Fine satin grain noise
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-450, 0)
noise.inputs["Scale"].default_value = 180.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.65
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

# Subtle color variation (pale warm silver-beige champagne)
color_ramp = nodes.new(type="ShaderNodeValToRGB")
color_ramp.location = (-200, 180)
color_ramp.color_ramp.elements[0].position = 0.3
color_ramp.color_ramp.elements[0].color = (0.86, 0.81, 0.74, 1.0)
color_ramp.color_ramp.elements[1].position = 0.7
color_ramp.color_ramp.elements[1].color = (0.92, 0.87, 0.80, 1.0)
links.new(noise.outputs["Fac"], color_ramp.inputs["Fac"])
links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

# Subtle roughness variation around 0.28
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-200, -40)
map_rough.inputs["From Min"].default_value = 0.0
map_rough.inputs["From Max"].default_value = 1.0
map_rough.inputs["To Min"].default_value = 0.25
map_rough.inputs["To Max"].default_value = 0.31
links.new(noise.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

# Very subtle satin micro-bump
bump = nodes.new(type="ShaderNodeBump")
bump.location = (-150, -240)
bump.inputs["Strength"].default_value = 0.03
bump.inputs["Distance"].default_value = 0.001
links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
