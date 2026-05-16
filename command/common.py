import bpy


def vec(value):
    return [float(v) for v in value]


def sync_mesh_data(obj):
    if obj.type == "MESH" and obj.mode == "EDIT":
        obj.update_from_editmode()


def object_info(obj):
    sync_mesh_data(obj)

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


def object_context(obj):
    window, area, _, _ = find_viewport()
    region = find_viewport_region(area)

    override = {
        "active_object": obj,
        "object": obj,
        "selected_objects": [obj],
        "selected_editable_objects": [obj],
    }
    if window and area and region:
        override.update({
            "window": window,
            "area": area,
            "region": region,
        })

    return bpy.context.temp_override(**override)


def mode_set(obj, mode):
    with object_context(obj):
        bpy.ops.object.mode_set(mode=mode)


def mesh_select_mode(select_type):
    modes = {
        "VERT": (True, False, False),
        "EDGE": (False, True, False),
        "FACE": (False, False, True),
    }
    bpy.context.scene.tool_settings.mesh_select_mode = modes[select_type]
