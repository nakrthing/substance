import bpy

mat = bpy.data.materials.new(name="ReptileScaleLeather")
mat.use_nodes = True
nodes = mat.node_tree.nodes
links = mat.node_tree.links
nodes.clear()

output = nodes.new(type='ShaderNodeOutputMaterial')
output.location = (600, 0)

bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
bsdf.location = (300, 0)
links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])

tex_coord = nodes.new(type='ShaderNodeTexCoord')
tex_coord.location = (-600, 0)

voronoi = nodes.new(type='ShaderNodeTexVoronoi')
voronoi.location = (-350, 0)
voronoi.feature = 'F1'
voronoi.inputs['Scale'].default_value = 18.0
voronoi.inputs['Randomness'].default_value = 0.85
links.new(tex_coord.outputs['Object'], voronoi.inputs['Vector'])

color_ramp = nodes.new(type='ShaderNodeValToRGB')
color_ramp.location = (-50, 150)
cr_elements = color_ramp.color_ramp.elements
cr_elements[0].position = 0.0
cr_elements[0].color = (0.08, 0.11, 0.04, 1.0)
cr_elements[1].position = 0.75
cr_elements[1].color = (0.01, 0.015, 0.005, 1.0)
mid_elem = color_ramp.color_ramp.elements.new(0.45)
mid_elem.color = (0.04, 0.06, 0.02, 1.0)
links.new(voronoi.outputs['Distance'], color_ramp.inputs['Fac'])
links.new(color_ramp.outputs['Color'], bsdf.inputs['Base Color'])

rough_ramp = nodes.new(type='ShaderNodeValToRGB')
rough_ramp.location = (-50, -80)
r_elements = rough_ramp.color_ramp.elements
r_elements[0].position = 0.0
r_elements[0].color = (0.35, 0.35, 0.35, 1.0)
r_elements[1].position = 0.7
r_elements[1].color = (0.75, 0.75, 0.75, 1.0)
links.new(voronoi.outputs['Distance'], rough_ramp.inputs['Fac'])
links.new(rough_ramp.outputs['Color'], bsdf.inputs['Roughness'])

bump = nodes.new(type='ShaderNodeBump')
bump.location = (50, -300)
bump.invert = True
bump.inputs['Strength'].default_value = 0.45
bump.inputs['Distance'].default_value = 0.02
links.new(voronoi.outputs['Distance'], bump.inputs['Height'])
links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

obj = bpy.data.objects.get('ShaderBall')
if obj is not None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
