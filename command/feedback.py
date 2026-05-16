import bpy

from .base import Command, register_command
from .common import find_viewport, find_viewport_region, object_info, vec


@register_command
class GetSceneInfoCommand(Command):
    action = "get_scene_info"

    def execute(self, cmd):
        scene = bpy.context.scene
        active = bpy.context.view_layer.objects.active
        objects = [object_info(obj) for obj in scene.objects]
        counts_by_type = {}

        for obj in scene.objects:
            counts_by_type[obj.type] = counts_by_type.get(obj.type, 0) + 1

        return {
            "status": "ok",
            "scene": {
                "name": scene.name,
                "frame_current": scene.frame_current,
                "frame_start": scene.frame_start,
                "frame_end": scene.frame_end,
                "unit_system": scene.unit_settings.system,
            },
            "active_object": active.name if active else None,
            "object_count": len(scene.objects),
            "counts_by_type": counts_by_type,
            "objects": objects,
        }


@register_command
class GetViewportCommand(Command):
    action = "get_viewport"

    def execute(self, cmd):
        window, area, space, region_3d = find_viewport()
        if not space or not region_3d:
            return {
                "status": "ok",
                "viewport": None,
                "message": "No 3D viewport found",
            }

        return {
            "status": "ok",
            "viewport": {
                "screen": window.screen.name if window and window.screen else None,
                "area_width": area.width,
                "area_height": area.height,
                "view_perspective": region_3d.view_perspective,
                "view_location": vec(region_3d.view_location),
                "view_distance": float(region_3d.view_distance),
                "view_rotation": vec(region_3d.view_rotation),
                "is_perspective": region_3d.is_perspective,
                "lens": float(space.lens),
                "clip_start": float(space.clip_start),
                "clip_end": float(space.clip_end),
                "shading_type": space.shading.type,
                "overlay_show": space.overlay.show_overlays,
            },
        }


@register_command
class GetViewportObjectsCommand(Command):
    action = "get_viewport_objects"

    def execute(self, cmd):
        _, _, space, _ = find_viewport()
        visible_objects = []

        for obj in bpy.context.scene.objects:
            visible = obj.visible_get()
            if space and hasattr(obj, "visible_in_viewport_get"):
                visible = visible and obj.visible_in_viewport_get(space)

            if visible:
                visible_objects.append(object_info(obj))

        return {
            "status": "ok",
            "object_count": len(visible_objects),
            "objects": visible_objects,
        }


@register_command
class GetViewportVerticesCommand(Command):
    action = "get_viewport_vertices"

    def execute(self, cmd):
        _, area, space, region_3d = find_viewport()
        region = find_viewport_region(area)
        vertices_by_object = []

        try:
            from bpy_extras import view3d_utils
        except Exception:
            view3d_utils = None

        for obj in bpy.context.scene.objects:
            visible = obj.visible_get()
            if space and hasattr(obj, "visible_in_viewport_get"):
                visible = visible and obj.visible_in_viewport_get(space)

            if not visible or obj.type != "MESH":
                continue

            vertices = []
            for vertex in obj.data.vertices:
                world_location = obj.matrix_world @ vertex.co
                item = {
                    "index": vertex.index,
                    "co_local": vec(vertex.co),
                    "co_world": vec(world_location),
                    "selected": vertex.select,
                }

                if region and region_3d and view3d_utils:
                    screen_location = view3d_utils.location_3d_to_region_2d(
                        region,
                        region_3d,
                        world_location,
                    )
                    item["co_screen"] = vec(screen_location) if screen_location else None

                vertices.append(item)

            vertices_by_object.append({
                "object": obj.name,
                "vertex_count": len(vertices),
                "vertices": vertices,
            })

        return {
            "status": "ok",
            "object_count": len(vertices_by_object),
            "has_screen_coordinates": bool(region and region_3d and view3d_utils),
            "objects": vertices_by_object,
        }
