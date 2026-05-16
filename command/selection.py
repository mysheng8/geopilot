import bpy

from .base import Command, register_command
from .common import mesh_select_mode, mode_set


@register_command
class SelectObjectsCommand(Command):
    action = "select_objects"

    def execute(self, cmd):
        names = cmd.get("objects")
        if names is None:
            name = cmd.get("object") or cmd.get("obj_name")
            names = [name] if name else []

        mode = cmd.get("mode", "replace")
        active_name = cmd.get("active_object") or cmd.get("active")

        if not names:
            return {"error": "Missing object or objects"}

        if mode not in {"replace", "add", "remove", "toggle"}:
            return {"error": f"Unknown selection mode: {mode}"}

        objects = []
        missing = []
        for name in names:
            obj = bpy.data.objects.get(name)
            if obj:
                objects.append(obj)
            else:
                missing.append(name)

        if missing:
            return {
                "error": "Object not found",
                "missing_objects": missing,
            }

        active = bpy.context.view_layer.objects.active
        if active and active.mode != "OBJECT":
            mode_set(active, "OBJECT")

        if mode == "replace":
            bpy.ops.object.select_all(action="DESELECT")
            for obj in objects:
                obj.select_set(True)
        elif mode == "add":
            for obj in objects:
                obj.select_set(True)
        elif mode == "remove":
            for obj in objects:
                obj.select_set(False)
        elif mode == "toggle":
            for obj in objects:
                obj.select_set(not obj.select_get())

        active_obj = None
        if active_name:
            active_obj = bpy.data.objects.get(active_name)
            if not active_obj:
                return {"error": f"Active object not found: {active_name}"}
            if not active_obj.select_get():
                active_obj.select_set(True)
        elif objects and mode != "remove":
            active_obj = objects[-1]

        if active_obj:
            bpy.context.view_layer.objects.active = active_obj

        selected = [
            obj.name
            for obj in bpy.context.scene.objects
            if obj.select_get()
        ]
        active = bpy.context.view_layer.objects.active

        return {
            "status": "ok",
            "mode": mode,
            "selected_count": len(selected),
            "selected_objects": selected,
            "active_object": active.name if active else None,
        }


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

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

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
            mode_set(obj, "EDIT")
            mesh_select_mode("VERT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "mode": mode,
            "selected_count": len(selected_indices),
            "selected_indices": selected_indices,
        }


@register_command
class SelectEdgesCommand(Command):
    action = "select_edges"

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
        max_index = len(obj.data.edges) - 1
        invalid_indices = sorted(index for index in index_set if index < 0 or index > max_index)
        if invalid_indices:
            return {
                "error": "Edge index out of range",
                "object": obj.name,
                "invalid_indices": invalid_indices,
                "valid_range": [0, max_index],
            }

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        if mode == "replace":
            for vertex in obj.data.vertices:
                vertex.select = False
            for edge in obj.data.edges:
                edge.select = edge.index in index_set
            for polygon in obj.data.polygons:
                polygon.select = False
        elif mode == "add":
            for index in index_set:
                obj.data.edges[index].select = True
        elif mode == "remove":
            for index in index_set:
                obj.data.edges[index].select = False
        elif mode == "toggle":
            for index in index_set:
                edge = obj.data.edges[index]
                edge.select = not edge.select

        obj.data.update()

        selected_indices = [
            edge.index
            for edge in obj.data.edges
            if edge.select
        ]

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("EDGE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "mode": mode,
            "selected_count": len(selected_indices),
            "selected_indices": selected_indices,
        }


@register_command
class SelectFacesCommand(Command):
    action = "select_faces"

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
        max_index = len(obj.data.polygons) - 1
        invalid_indices = sorted(index for index in index_set if index < 0 or index > max_index)
        if invalid_indices:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "invalid_indices": invalid_indices,
                "valid_range": [0, max_index],
            }

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        if mode == "replace":
            for vertex in obj.data.vertices:
                vertex.select = False
            for edge in obj.data.edges:
                edge.select = False
            for polygon in obj.data.polygons:
                polygon.select = polygon.index in index_set
        elif mode == "add":
            for index in index_set:
                obj.data.polygons[index].select = True
        elif mode == "remove":
            for index in index_set:
                obj.data.polygons[index].select = False
        elif mode == "toggle":
            for index in index_set:
                polygon = obj.data.polygons[index]
                polygon.select = not polygon.select

        obj.data.update()

        selected_indices = [
            polygon.index
            for polygon in obj.data.polygons
            if polygon.select
        ]

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("FACE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "mode": mode,
            "selected_count": len(selected_indices),
            "selected_indices": selected_indices,
        }
