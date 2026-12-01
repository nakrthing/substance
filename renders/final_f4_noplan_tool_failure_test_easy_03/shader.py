import bpy

# Create or replace material
mat_name = "WarmAmberResin"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
    mat.node_tree.nodes.clear()
else:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True

nt = mat.node_tree
nodes = nt.nodes
links = nt.links
nodes.clear()

# Output node
out = nodes.new("ShaderNodeOutputMaterial")
out.location = (600, 0)

# Principled BSDF
bsdf = nodes.new("ShaderNodeBsdfPrincipled")
bsdf.location = (200, 100)

# Warm amber honey base color
bsdf.inputs["Base Color"].default_value = (0.85, 0.36, 0.03, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.045
bsdf.inputs["IOR"].default_value = 1.53

# Translucent resin transmission
bsdf.inputs["Transmission Weight"].default_value = 0.80

# Subsurface scattering for honey-like depth
bsdf.inputs["Subsurface Weight"].default_value = 0.30
bsdf.inputs["Subsurface Scale"].default_value = 0.08
bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.10)

# Smooth glossy polish coat
bsdf.inputs["Coat Weight"].default_value = 0.40
bsdf.inputs["Coat Roughness"].default_value = 0.02
bsdf.inputs["Coat IOR"].default_value = 1.55

# Subtle volume absorption for rich amber depth in thicker regions
vol_abs = nodes.new("ShaderNodeVolumeAbsorption")
vol_abs.location = (200, -250)
vol_abs.inputs["Color"].default_value = (0.92, 0.42, 0.05, 1.0)
vol_abs.inputs["Density"].default_value = 1.8

# Connect to Material Output
links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])

# Assign material to ShaderBall
obj = bpy.data.objects.get("ShaderBall")
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
