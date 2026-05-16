import bpy

from .base import Command, register_command


@register_command
class CreateCubeCommand(Command):
    action = "create_cube"

    def execute(self, cmd):
        bpy.ops.mesh.primitive_cube_add()
        return {"status": "cube created"}
