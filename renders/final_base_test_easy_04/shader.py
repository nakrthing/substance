import bpy

mat = bpy.data.materials.new(name="CobaltEnamel")
mat.use_nodes = True

nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output_node = nodes.new(type="ShaderNodeOutputMaterial")
output_node.location = (300, 0)

bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
bsdf.location = (0, 0)

bsdf.inputs["Base Color"].default_value = (0.012, 0.085, 0.48, 1.0)
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.12
bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Weight"].default_value = 1.0
bsdf.inputs["Coat Roughness"].default_value = 0.02
bsdf.inputs["Coat IOR"].default_value = 1.5

links.new(bsdf.outputs["BSDF"], output_node.inputs["Surface"])

obj = bpy.data.objects["ShaderBall"]
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)
