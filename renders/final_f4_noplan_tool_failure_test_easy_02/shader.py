import bpy

# Create or replace material
mat_name = "Mirror_Chrome_Steel"
if mat_name in bpy.data.materials:
    mat = bpy.data.materials[mat_name]
else:
    mat = bpy.data.materials.new(name=mat_name)

mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

# Output node
output_node = nodes.new(type='ShaderNodeOutputMaterial')
output_node.location = (300, 0)

# Principled BSDF
bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (0, 0)

# Mirror-polished chrome steel settings
bsdf.inputs['Base Color'].default_value = (0.88, 0.88, 0.89, 1.0)
bsdf.inputs['Metallic'].default_value = 1.0
bsdf.inputs['Roughness'].default_value = 0.04

# Link BSDF to Output
links.new(bsdf.outputs['BSDF'], output_node.inputs['Surface'])

# Assign to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
