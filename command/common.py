import bpy


def vec(value):
    return [float(v) for v in value]


def object_info(obj):
    info = {
        "name": obj.name,
        "type": obj.type,
        "visible": obj.visible_get(),
        "selected": obj.select_get(),
        "location": vec(obj.location),
        "rotation_euler": vec(obj.rotation_euler),
        "scale": vec(obj.scale),
        "dimensions": vec(obj.dimensions),
        "bound_box": [vec(corner) for corner in obj.bound_box],
        "materials": [mat.name for mat in obj.data.materials if mat]
        if hasattr(obj.data, "materials")
        else [],
    }

    if obj.type == "MESH":
        mesh = obj.data
        info.update({
            "vertices": len(mesh.vertices),
            "edges": len(mesh.edges),
            "faces": len(mesh.polygons),
            "tris_estimate": sum(max(len(poly.vertices) - 2, 0) for poly in mesh.polygons),
        })

    return info


def find_viewport():
    for window in bpy.context.window_manager.windows:
        screen = window.screen
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    return window, area, space, space.region_3d
    return None, None, None, None


def find_viewport_region(area):
    if not area:
        return None

    for region in area.regions:
        if region.type == "WINDOW":
            return region

    return None
