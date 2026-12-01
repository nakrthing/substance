import bpy

# Ensure we have the target object
obj = bpy.data.objects.get("ShaderBall")
if obj is None:
    raise RuntimeError("Object 'ShaderBall' not found.")

# Create or reuse material
mat_name = "Chrome_Steel"
mat = bpy.data.materials.get(mat_name)
if mat is None:
    mat = bpy.data.materials.new(name=mat_name)
mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output & Principled BSDF
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (500, 0)

bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (200, 0)
bsdf.inputs["Base Color"].default_value = (0.91, 0.915, 0.92, 1.0)
bsdf.inputs["Metallic"].default_value = 1.0
bsdf.inputs["IOR"].default_value = 2.5

# Texture Coordinate (Object)
tex_coord = nodes.new("ShaderNodeTexCoord")
tex_coord.location = (-600, 0)

# High-frequency subtle Noise for micro-roughness & micro-bump
noise = nodes.new("ShaderNodeTexNoise")
noise.location = (-350, 0)
noise.inputs["Scale"].default_value = 120.0
noise.inputs["Detail"].default_value = 6.0
noise.inputs["Roughness"].default_value = 0.55

# Map Range for Roughness (~0.035 to 0.045)
map_rough = nodes.new("ShaderNodeMapRange")
map_rough.location = (-100, 80)
map_rough.inputs["From Min"].default_value = 0.2
map_rough.inputs["From Max"].default_value = 0.8
map_rough.inputs["To Min"].default_value = 0.035
map_rough.inputs["To Max"].default_value = 0.045
map_rough.clamp = True

# Subtle micro-bump
bump = nodes.new("ShaderNodeBump")
bump.location = (-100, -160)
bump.inputs["Strength"].default_value = 0.04
bump.inputs["Distance"].default_value = 0.0005

# Links
links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
links.new(noise.outputs["Fac"], map_rough.inputs["Value"])
links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

links.new(noise.outputs["Fac"], bump.inputs["Height"])
links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

# Assign material to ShaderBall
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
