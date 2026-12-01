import bpy

# Create or reuse material
mat_name = "Chrome_Steel_Polished"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nt = mat.node_tree
nodes = nt.nodes
links = nt.links

# Clear existing nodes
nodes.clear()

# Output node
output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (250, 0)
bsdf.inputs["Base Color"].default_value = (0.95, 0.96, 0.98, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0

# Texture Coordinates (Object)
tex_coord = nodes.new(type="ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

# Fine Noise Texture for subtle roughness & micro-bump variation
noise = nodes.new(type="ShaderNodeTexNoise")
noise.location = (-350, 0)
noise.inputs["Scale"].default_value = 60.0
noise.inputs["Detail"].default_value = 4.0
noise.inputs["Roughness"].default_value = 0.5

# Map Range for Roughness (0.03 to 0.05, centered at ~0.04)
map_rough = nodes.new(type="ShaderNodeMapRange")
map_rough.location = (-50, 50)
map_rough.inputs["From Min"].default_value = 0.2
map_rough.inputs["From Max"].default_value = 0.8
map_rough.inputs["To Min"].default_value = 0.03
map_rough.inputs["To Max"].default_value = 0.05
map_rough.clamp = True

# Subtle micro-bump for realistic polish
bump = nodes.new(type="ShaderNodeBump")
bump.location = (-50, -180)
bump.inputs["Strength"].default_value = 0.005
bump.inputs["Distance"].default_value = 0.001

# Links
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

# Assign to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
