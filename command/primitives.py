import bpy

from .base import Command, register_command


@register_command
class CreateCubeCommand(Command):
    action = "create_cube"

    def execute(self, cmd):
        bpy.ops.mesh.primitive_cube_add()
        return {"status": "cube created"}


@register_command
class CreateCylinderCommand(Command):
    action = "create_cylinder"

    def execute(self, cmd):
        vertices = int(cmd.get("vertices", 32))
        radius = float(cmd.get("radius", 1.0))
        depth = float(cmd.get("depth", 2.0))
        location = cmd.get("location", (0.0, 0.0, 0.0))

        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices,
            radius=radius,
            depth=depth,
            location=location,
        )
        obj = bpy.context.view_layer.objects.active

        return {
            "status": "ok",
            "object": obj.name if obj else None,
            "type": "cylinder",
            "vertices": vertices,
            "radius": radius,
            "depth": depth,
            "location": list(location),
        }
