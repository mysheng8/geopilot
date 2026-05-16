import bpy

from .base import Command, register_command


@register_command
class SelectVerticesCommand(Command):
    action = "select_vertices"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        indices = cmd.get("indices", [])
        mode = cmd.get("mode", "replace")

        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        if mode not in {"replace", "add", "remove", "toggle"}:
            return {"error": f"Unknown selection mode: {mode}"}

        index_set = {int(index) for index in indices}
        max_index = len(obj.data.vertices) - 1
        invalid_indices = sorted(index for index in index_set if index < 0 or index > max_index)
        if invalid_indices:
            return {
                "error": "Vertex index out of range",
                "object": obj.name,
                "invalid_indices": invalid_indices,
                "valid_range": [0, max_index],
            }

        previous_mode = bpy.context.object.mode if bpy.context.object else "OBJECT"

        if previous_mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        if mode == "replace":
            for vertex in obj.data.vertices:
                vertex.select = vertex.index in index_set
        elif mode == "add":
            for index in index_set:
                obj.data.vertices[index].select = True
        elif mode == "remove":
            for index in index_set:
                obj.data.vertices[index].select = False
        elif mode == "toggle":
            for index in index_set:
                vertex = obj.data.vertices[index]
                vertex.select = not vertex.select

        obj.data.update()

        selected_indices = [
            vertex.index
            for vertex in obj.data.vertices
            if vertex.select
        ]

        if cmd.get("enter_edit_mode", True):
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_mode(type="VERT")
        elif previous_mode != "OBJECT":
            bpy.ops.object.mode_set(mode=previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "mode": mode,
            "selected_count": len(selected_indices),
            "selected_indices": selected_indices,
        }
