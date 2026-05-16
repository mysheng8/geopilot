from mathutils import Quaternion, Vector

from .base import Command, register_command
from .common import find_viewport, vec


def viewport_info():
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
class SetViewportCommand(Command):
    action = "set_viewport"

    def execute(self, cmd):
        _, area, space, region_3d = find_viewport()
        if not space or not region_3d:
            return {
                "error": "No 3D viewport found",
            }

        field_errors = {}

        def set_field(name, setter):
            if name not in cmd:
                return

            try:
                setter(cmd[name])
            except Exception as e:
                field_errors[name] = str(e)

        set_field("view_location", lambda value: setattr(region_3d, "view_location", Vector(value)))
        set_field("view_distance", lambda value: setattr(region_3d, "view_distance", float(value)))
        set_field("view_rotation", lambda value: setattr(region_3d, "view_rotation", Quaternion(value)))
        set_field("view_perspective", lambda value: setattr(region_3d, "view_perspective", value))
        set_field("lens", lambda value: setattr(space, "lens", float(value)))
        set_field("clip_start", lambda value: setattr(space, "clip_start", float(value)))
        set_field("clip_end", lambda value: setattr(space, "clip_end", float(value)))
        set_field("shading_type", lambda value: setattr(space.shading, "type", value))
        set_field("overlay_show", lambda value: setattr(space.overlay, "show_overlays", bool(value)))

        if area:
            area.tag_redraw()

        result = viewport_info()
        if field_errors:
            result["field_errors"] = field_errors

        return result
