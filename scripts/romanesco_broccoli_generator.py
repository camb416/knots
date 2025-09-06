import bpy
import bmesh
import mathutils
from mathutils import Vector
import math
import datetime

def clear_scene_except_keep():
    """Clear all objects except those in the 'keep' collection"""
    # Get the keep collection
    keep_collection = None
    for collection in bpy.data.collections:
        if collection.name.lower() == 'keep':
            keep_collection = collection
            break
    
    # Get objects to keep
    keep_objects = set()
    if keep_collection:
        keep_objects = set(keep_collection.objects)
    
    # Delete objects not in keep collection
    bpy.ops.object.select_all(action='DESELECT')
    for obj in bpy.context.scene.objects:
        if obj not in keep_objects:
            obj.select_set(True)
    
    bpy.ops.object.delete()

def create_romanesco_spiral_points(center, radius, height, spiral_count=5, point_count=100):
    """Generate points following romanesco spiral pattern"""
    points = []
    golden_angle = 2 * math.pi * (1 - 1/1.618033988749)  # Golden angle
    
    for i in range(point_count):
        # Fibonacci spiral
        angle = i * golden_angle
        r = radius * math.sqrt(i / point_count)
        
        # Height variation following spiral
        z = height * (i / point_count) ** 0.5
        
        x = center.x + r * math.cos(angle)
        y = center.y + r * math.sin(angle)
        z = center.z + z
        
        points.append(Vector((x, y, z)))
    
    return points

def create_cone_floret(location, scale=1.0, rotation=(0, 0, 0)):
    """Create a single cone-shaped floret"""
    bpy.ops.mesh.primitive_cone_add(
        vertices=8,
        radius1=0.1 * scale,
        radius2=0.02 * scale,
        depth=0.3 * scale,
        location=location
    )
    
    cone = bpy.context.active_object
    cone.rotation_euler = rotation
    
    # Add subdivision surface for smoother look
    bpy.ops.object.modifier_add(type='SUBSURF')
    cone.modifiers["Subdivision Surface"].levels = 2
    
    return cone

def create_romanesco_geometry_nodes():
    """Create a geometry nodes setup for romanesco broccoli"""
    # Create a plane as base object
    bpy.ops.mesh.primitive_plane_add(size=0.1, location=(0, 0, 0))
    base_obj = bpy.context.active_object
    base_obj.name = "Romanesco_Base"
    
    # Add geometry nodes modifier
    geo_nodes_mod = base_obj.modifiers.new(name="Romanesco_Nodes", type='NODES')
    
    # Create new node group
    node_group = bpy.data.node_groups.new(name="Romanesco_Generator", type='GeometryNodeTree')
    geo_nodes_mod.node_group = node_group
    
    # Create nodes
    nodes = node_group.nodes
    links = node_group.links
    
    # Clear default nodes
    nodes.clear()
    
    # Input and Output nodes
    group_input = nodes.new('NodeGroupInput')
    group_output = nodes.new('NodeGroupOutput')
    group_input.location = (-800, 0)
    group_output.location = (800, 0)
    
    # Create geometry input/output sockets
    node_group.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    node_group.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    
    # Distribute points in spiral
    distribute_points = nodes.new('GeometryNodeDistributePointsOnFaces')
    distribute_points.location = (-600, 0)
    distribute_points.distribute_method = 'POISSON'
    distribute_points.inputs['Distance Min'].default_value = 0.1
    distribute_points.inputs['Density Max'].default_value = 500
    
    # Instance cone geometry
    cone_mesh = nodes.new('GeometryNodeMeshCone')
    cone_mesh.location = (-400, -200)
    cone_mesh.inputs['Vertices'].default_value = 8
    cone_mesh.inputs['Radius Top'].default_value = 0.02
    cone_mesh.inputs['Radius Bottom'].default_value = 0.08
    cone_mesh.inputs['Depth'].default_value = 0.2
    
    # Instance on points
    instance_on_points = nodes.new('GeometryNodeInstanceOnPoints')
    instance_on_points.location = (-200, 0)
    
    # Realize instances
    realize_instances = nodes.new('GeometryNodeRealizeInstances')
    realize_instances.location = (0, 0)
    
    # Set material
    set_material = nodes.new('GeometryNodeSetMaterial')
    set_material.location = (200, 0)
    
    # Add some randomization for natural look
    random_value = nodes.new('FunctionNodeRandomValue')
    random_value.location = (-400, 100)
    random_value.data_type = 'FLOAT_VECTOR'
    
    # Scale instances with some variation
    scale_instances = nodes.new('GeometryNodeScaleInstances')
    scale_instances.location = (-100, 0)
    
    # Connect nodes
    links.new(group_input.outputs['Geometry'], distribute_points.inputs['Mesh'])
    links.new(distribute_points.outputs['Points'], instance_on_points.inputs['Points'])
    links.new(cone_mesh.outputs['Mesh'], instance_on_points.inputs['Instance'])
    links.new(instance_on_points.outputs['Instances'], scale_instances.inputs['Instances'])
    links.new(scale_instances.outputs['Instances'], realize_instances.inputs['Geometry'])
    links.new(realize_instances.outputs['Geometry'], set_material.inputs['Geometry'])
    links.new(set_material.outputs['Geometry'], group_output.inputs['Geometry'])
    
    # Add some scale randomization
    links.new(random_value.outputs['Value'], scale_instances.inputs['Scale'])
    
    return base_obj

def create_romanesco_material():
    """Create a material for romanesco broccoli"""
    mat = bpy.data.materials.new(name="Romanesco_Material")
    mat.use_nodes = True
    
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Clear default nodes
    nodes.clear()
    
    # Create nodes
    output = nodes.new('ShaderNodeOutputMaterial')
    principled = nodes.new('ShaderNodeBsdfPrincipled')
    noise = nodes.new('ShaderNodeTexNoise')
    color_ramp = nodes.new('ShaderNodeValToRGB')
    mapping = nodes.new('ShaderNodeMapping')
    tex_coord = nodes.new('ShaderNodeTexCoord')
    
    # Position nodes
    output.location = (300, 0)
    principled.location = (100, 0)
    color_ramp.location = (-100, 0)
    noise.location = (-300, 0)
    mapping.location = (-500, 0)
    tex_coord.location = (-700, 0)
    
    # Set up noise texture for variation
    noise.inputs['Scale'].default_value = 5.0
    noise.inputs['Detail'].default_value = 10.0
    noise.inputs['Roughness'].default_value = 0.5
    
    # Set up color ramp for green variations
    color_ramp.color_ramp.elements[0].color = (0.1, 0.3, 0.1, 1.0)  # Dark green
    color_ramp.color_ramp.elements[1].color = (0.3, 0.6, 0.2, 1.0)  # Light green
    
    # Set material properties
    principled.inputs['Base Color'].default_value = (0.2, 0.5, 0.15, 1.0)
    principled.inputs['Roughness'].default_value = 0.8
    # Check if Subsurface Weight exists (Blender 4.0+)
    if 'Subsurface Weight' in principled.inputs:
        principled.inputs['Subsurface Weight'].default_value = 0.1
    elif 'Subsurface' in principled.inputs:
        principled.inputs['Subsurface'].default_value = 0.1
    
    # Connect nodes
    links.new(tex_coord.outputs['Generated'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], color_ramp.inputs['Fac'])
    links.new(color_ramp.outputs['Color'], principled.inputs['Base Color'])
    links.new(principled.outputs['BSDF'], output.inputs['Surface'])
    
    return mat

def create_romanesco_procedural():
    """Create romanesco using procedural generation with multiple scales"""
    # Create material first
    material = create_romanesco_material()
    
    # Create main geometry with geometry nodes
    main_obj = create_romanesco_geometry_nodes()
    
    # Scale the base plane to create the spiral distribution
    main_obj.scale = (2.0, 2.0, 1.0)
    
    # Apply material
    if main_obj.data.materials:
        main_obj.data.materials[0] = material
    else:
        main_obj.data.materials.append(material)
    
    # Add additional layers for fractal effect
    for i in range(3):
        # Duplicate and scale down
        bpy.ops.object.duplicate()
        layer_obj = bpy.context.active_object
        layer_obj.name = f"Romanesco_Layer_{i+1}"
        
        scale_factor = 0.6 ** (i + 1)
        layer_obj.scale = (scale_factor, scale_factor, scale_factor)
        layer_obj.location.z += 0.3 * (i + 1)
        
        # Rotate slightly for natural variation
        layer_obj.rotation_euler.z += math.radians(45 * (i + 1))
    
    # Select main object
    bpy.ops.object.select_all(action='DESELECT')
    main_obj.select_set(True)
    bpy.context.view_layer.objects.active = main_obj
    
    return main_obj

def main():
    """Main function to create romanesco broccoli"""
    # Clear scene except keep collection
    clear_scene_except_keep()
    
    # Set cursor to origin
    bpy.context.scene.cursor.location = (0, 0, 0)
    
    # Create romanesco
    romanesco = create_romanesco_procedural()
    
    # Position at cursor
    romanesco.location = bpy.context.scene.cursor.location
    
    # Save file with timestamp
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"romanesco_broccoli_fractal_{timestamp}.blend"
    filepath = f"/Users/cameron.browning/dev/my-blender-mcp-project/{filename}"
    
    bpy.ops.wm.save_as_mainfile(filepath=filepath)
    print(f"Saved romanesco broccoli to: {filename}")
    
    return romanesco

if __name__ == "__main__":
    main()
