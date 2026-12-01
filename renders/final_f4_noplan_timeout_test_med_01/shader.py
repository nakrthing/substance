import bpy

# Create new material
mat = bpy.data.materials.new(name="Checkerboard_Vinyl_Tiles")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links

# Clear default nodes
nodes.clear()

# Output node
output_node = nodes.new(type='ShaderNodeOutputMaterial')
output_node.location = (600, 0)

# Principled BSDF
bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (300, 0)
bsdf.inputs['IOR'].default_value = 1.5
bsdf.inputs['Specular IOR Level'].default_value = 0.5
links.new(bsdf.outputs['BSDF'], output_node.inputs['Surface'])

# Texture Coordinate
tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-600, 0)

# Checker Texture for classic black and cream tiles
checker = nodes.new(type='ShaderNodeTexChecker')
checker.location = (-200, 200)
checker.inputs['Scale'].default_value = 6.0
# Classic vinyl black (slightly lifted from pure 0)
checker.inputs['Color1'].default_value = (0.018, 0.018, 0.02, 1.0)
# Classic warm cream
checker.inputs['Color2'].default_value = (0.78, 0.71, 0.56, 1.0)
links.new(tex_coord.outputs['Object'], checker.inputs['Vector'])
links.new(checker.outputs['Color'], bsdf.inputs['Base Color'])

# Subtle surface noise for vinyl sheen variation and micro-bump
noise = nodes.new(type='ShaderNodeTexNoise')
noise.location = (-350, -150)
noise.inputs['Scale'].default_value = 35.0
noise.inputs['Detail'].default_value = 4.0
noise.inputs['Roughness'].default_value = 0.55
links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

# Map Range for subtle specular sheen roughness (0.18 - 0.30)
map_range = nodes.new(type='ShaderNodeMapRange')
map_range.location = (-100, -100)
map_range.inputs['From Min'].default_value = 0.25
map_range.inputs['From Max'].default_value = 0.75
map_range.inputs['To Min'].default_value = 0.18
map_range.inputs['To Max'].default_value = 0.30
links.new(noise.outputs['Fac'], map_range.inputs['Value'])
links.new(map_range.outputs['Result'], bsdf.inputs['Roughness'])

# Very subtle bump for vinyl texture
bump = nodes.new(type='ShaderNodeBump')
bump.location = (50, -280)
bump.inputs['Strength'].default_value = 0.025
bump.inputs['Distance'].default_value = 0.005
links.new(noise.outputs['Fac'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

# Assign material to ShaderBall
obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
