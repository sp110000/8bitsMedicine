"""Dispersión procedural con Geometry Nodes (instancias, sin duplicar malla): hierba, rocas, multitudes."""
from __future__ import annotations
import bpy


def collection_of(objs, name):
    col = bpy.data.collections.new(name)
    for o in objs:
        if o.name not in col.objects: col.objects.link(o)
    return col


def scatter(target, col, density=100.0, scale=(0.8, 1.3), seed=0, align=True, mask_vgroup=None, droplets=None, max_dist=None):
    """Añade un modificador GN a `target` que instancia la colección `col` sobre su superficie.
    droplets=(objeto, densidad) añade gotas instanciadas sobre la geometría realizada de las instancias."""
    ng = bpy.data.node_groups.new(f"scatter_{col.name}", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "POISSON"
    dist.inputs["Density Max"].default_value = density; dist.inputs["Distance Min"].default_value = 0.0
    dist.inputs["Seed"].default_value = seed
    L.new(gi.outputs[0], dist.inputs["Mesh"])
    if mask_vgroup:
        na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = mask_vgroup
        L.new(na.outputs["Attribute"], dist.inputs["Density Factor"])
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    inst = N.new("GeometryNodeInstanceOnPoints"); inst.inputs["Pick Instance"].default_value = True
    L.new(dist.outputs["Points"], inst.inputs["Points"]); L.new(ci.outputs[0], inst.inputs["Instance"])
    ridx = N.new("FunctionNodeRandomValue"); ridx.data_type = "INT"; ridx.inputs["Max"].default_value = 10000; ridx.inputs["Seed"].default_value = seed + 1
    L.new(ridx.outputs["Value"], inst.inputs["Instance Index"])
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"; rs.inputs["Min"].default_value = scale[0]; rs.inputs["Max"].default_value = scale[1]
    rs.inputs["Seed"].default_value = seed + 2
    L.new(rs.outputs["Value"], inst.inputs["Scale"])
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"; rr.inputs["Max"].default_value = (0.12, 0.12, 6.283)
    rr.inputs["Min"].default_value = (-0.12, -0.12, 0); rr.inputs["Seed"].default_value = seed + 3
    L.new(rr.outputs["Value"], inst.inputs["Rotation"])
    out = inst.outputs["Instances"]
    if max_dist is not None:
        pass
    if droplets:
        obj, dens = droplets
        real = N.new("GeometryNodeRealizeInstances"); L.new(out, real.inputs["Geometry"])
        d2 = N.new("GeometryNodeDistributePointsOnFaces"); d2.inputs["Density"].default_value = dens; d2.inputs["Seed"].default_value = seed + 7
        L.new(real.outputs[0], d2.inputs["Mesh"])
        oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = obj
        i2 = N.new("GeometryNodeInstanceOnPoints"); L.new(d2.outputs["Points"], i2.inputs["Points"]); L.new(oi.outputs["Geometry"], i2.inputs["Instance"])
        r2 = N.new("FunctionNodeRandomValue"); r2.data_type = "FLOAT"; r2.inputs["Min"].default_value = 0.4; r2.inputs["Max"].default_value = 1.6
        L.new(r2.outputs["Value"], i2.inputs["Scale"])
        j = N.new("GeometryNodeJoinGeometry"); L.new(real.outputs[0], j.inputs[0]); L.new(i2.outputs[0], j.inputs[0])
        out = j.outputs[0]
    join = N.new("GeometryNodeJoinGeometry"); L.new(gi.outputs[0], join.inputs[0]); L.new(out, join.inputs[0])
    L.new(join.outputs[0], go.inputs[0])
    mod = target.modifiers.new("scatter", "NODES"); mod.node_group = ng
    return mod
