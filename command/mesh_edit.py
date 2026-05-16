import bpy

from .base import Command, register_command
from .common import mesh_select_mode, mode_set, object_context


def active_mesh_object(cmd):
    obj_name = cmd.get("object") or cmd.get("obj_name")
    if not obj_name:
        return None, {"error": "Missing object"}

    obj = bpy.data.objects.get(obj_name)
    if not obj:
        return None, {"error": f"Object not found: {obj_name}"}

    if obj.type != "MESH":
        return None, {"error": f"Object is not a mesh: {obj_name}"}

    return obj, None


def selected_edge_index(obj):
    selected = [
        edge.index
        for edge in obj.data.edges
        if edge.select
    ]
    if len(selected) == 1:
        return selected[0], None

    if not selected:
        return None, {"error": "Missing edge_index and no selected edge found"}

    return None, {
        "error": "Missing edge_index and multiple selected edges found",
        "selected_edges": selected,
    }


def mesh_counts(obj):
    return {
        "vertices": len(obj.data.vertices),
        "edges": len(obj.data.edges),
        "faces": len(obj.data.polygons),
    }


def face_indices(obj, cmd):
    indices = cmd.get("indices", cmd.get("faces"))
    if indices is None:
        indices = [
            polygon.index
            for polygon in obj.data.polygons
            if polygon.select
        ]

    index_set = {int(index) for index in indices}
    if not index_set:
        return None, {"error": "Missing face indices and no selected faces found"}

    max_index = len(obj.data.polygons) - 1
    invalid = sorted(index for index in index_set if index < 0 or index > max_index)
    if invalid:
        return None, {
            "error": "Face index out of range",
            "object": obj.name,
            "invalid_indices": invalid,
            "valid_range": [0, max_index],
        }

    return sorted(index_set), None


def vertex_indices(obj, cmd):
    indices = cmd.get("indices", cmd.get("vertices"))
    if indices is None:
        indices = [
            vertex.index
            for vertex in obj.data.vertices
            if vertex.select
        ]

    index_set = {int(index) for index in indices}
    if not index_set:
        return None, {"error": "Missing vertex indices and no selected vertices found"}

    max_index = len(obj.data.vertices) - 1
    invalid = sorted(index for index in index_set if index < 0 or index > max_index)
    if invalid:
        return None, {
            "error": "Vertex index out of range",
            "object": obj.name,
            "invalid_indices": invalid,
            "valid_range": [0, max_index],
        }

    return sorted(index_set), None


def edge_indices(obj, cmd):
    indices = cmd.get("indices", cmd.get("edges"))
    if indices is None:
        indices = [
            edge.index
            for edge in obj.data.edges
            if edge.select
        ]

    index_set = {int(index) for index in indices}
    if not index_set:
        return None, {"error": "Missing edge indices and no selected edges found"}

    max_index = len(obj.data.edges) - 1
    invalid = sorted(index for index in index_set if index < 0 or index > max_index)
    if invalid:
        return None, {
            "error": "Edge index out of range",
            "object": obj.name,
            "invalid_indices": invalid,
            "valid_range": [0, max_index],
        }

    return sorted(index_set), None


@register_command
class LoopCutCommand(Command):
    action = "loop_cut"

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        edge_index = cmd.get("edge_index")
        if edge_index is None:
            edge_index, error = selected_edge_index(obj)
            if error:
                return error
        edge_index = int(edge_index)

        max_edge_index = len(obj.data.edges) - 1
        if edge_index < 0 or edge_index > max_edge_index:
            return {
                "error": "Edge index out of range",
                "object": obj.name,
                "edge_index": edge_index,
                "valid_range": [0, max_edge_index],
            }

        number_cuts = int(cmd.get("number_cuts", cmd.get("cuts", 1)))
        smoothness = float(cmd.get("smoothness", 0.0))
        slide = float(cmd.get("slide", 0.0))
        falloff = cmd.get("falloff", "INVERSE_SQUARE")
        use_even = bool(cmd.get("use_even", False))
        use_clamp = bool(cmd.get("use_clamp", True))

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        for vertex in obj.data.vertices:
            vertex.select = False
        for edge in obj.data.edges:
            edge.select = edge.index == edge_index
        for polygon in obj.data.polygons:
            polygon.select = False
        obj.data.update()

        mesh_select_mode("EDGE")
        mode_set(obj, "EDIT")

        before = mesh_counts(obj)

        with object_context(obj):
            bpy.ops.mesh.loopcut_slide(
                MESH_OT_loopcut={
                    "number_cuts": number_cuts,
                    "smoothness": smoothness,
                    "falloff": falloff,
                    "object_index": 0,
                    "edge_index": edge_index,
                    "mesh_select_mode_init": (False, True, False),
                },
                TRANSFORM_OT_edge_slide={
                    "value": slide,
                    "single_side": False,
                    "use_even": use_even,
                    "flipped": False,
                    "use_clamp": use_clamp,
                    "mirror": False,
                    "snap": False,
                },
            )

        mode_set(obj, "OBJECT")
        after = mesh_counts(obj)

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("EDGE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "loop_cut",
            "edge_index": edge_index,
            "number_cuts": number_cuts,
            "before": before,
            "after": after,
        }


@register_command
class RemoveFacesCommand(Command):
    action = "remove_faces"
    aliases = ("delete_faces",)

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        indices, error = face_indices(obj, cmd)
        if error:
            return error

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        index_set = set(indices)
        for vertex in obj.data.vertices:
            vertex.select = False
        for edge in obj.data.edges:
            edge.select = False
        for polygon in obj.data.polygons:
            polygon.select = polygon.index in index_set
        obj.data.update()

        before = mesh_counts(obj)

        mesh_select_mode("FACE")
        mode_set(obj, "EDIT")
        with object_context(obj):
            bpy.ops.mesh.delete(type="FACE")

        mode_set(obj, "OBJECT")
        after = mesh_counts(obj)

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("FACE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "remove_faces",
            "removed_indices": indices,
            "removed_count": before["faces"] - after["faces"],
            "before": before,
            "after": after,
        }


@register_command
class RemoveVerticesCommand(Command):
    action = "remove_vertices"
    aliases = ("delete_vertices",)

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        indices, error = vertex_indices(obj, cmd)
        if error:
            return error

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        index_set = set(indices)
        for vertex in obj.data.vertices:
            vertex.select = vertex.index in index_set
        for edge in obj.data.edges:
            edge.select = False
        for polygon in obj.data.polygons:
            polygon.select = False
        obj.data.update()

        before = mesh_counts(obj)

        mesh_select_mode("VERT")
        mode_set(obj, "EDIT")
        with object_context(obj):
            bpy.ops.mesh.delete(type="VERT")

        mode_set(obj, "OBJECT")
        after = mesh_counts(obj)

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("VERT")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "remove_vertices",
            "removed_indices": indices,
            "removed_count": before["vertices"] - after["vertices"],
            "before": before,
            "after": after,
        }


@register_command
class RemoveEdgesCommand(Command):
    action = "remove_edges"
    aliases = ("delete_edges",)

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        indices, error = edge_indices(obj, cmd)
        if error:
            return error

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        index_set = set(indices)
        for vertex in obj.data.vertices:
            vertex.select = False
        for edge in obj.data.edges:
            edge.select = edge.index in index_set
        for polygon in obj.data.polygons:
            polygon.select = False
        obj.data.update()

        before = mesh_counts(obj)

        mesh_select_mode("EDGE")
        mode_set(obj, "EDIT")
        with object_context(obj):
            bpy.ops.mesh.delete(type="EDGE")

        mode_set(obj, "OBJECT")
        after = mesh_counts(obj)

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("EDGE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "remove_edges",
            "removed_indices": indices,
            "removed_count": before["edges"] - after["edges"],
            "before": before,
            "after": after,
        }


@register_command
class InsetFacesCommand(Command):
    action = "inset_faces"

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        indices, error = face_indices(obj, cmd)
        if error:
            return error

        thickness = float(cmd.get("thickness", 0.1))
        depth = float(cmd.get("depth", 0.0))
        use_boundary = bool(cmd.get("use_boundary", True))
        use_even_offset = bool(cmd.get("use_even_offset", True))
        use_relative_offset = bool(cmd.get("use_relative_offset", False))
        use_edge_rail = bool(cmd.get("use_edge_rail", False))
        use_outset = bool(cmd.get("use_outset", False))
        use_select_inset = bool(cmd.get("use_select_inset", True))
        use_individual = bool(cmd.get("use_individual", False))
        use_interpolate = bool(cmd.get("use_interpolate", True))

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        index_set = set(indices)
        for vertex in obj.data.vertices:
            vertex.select = False
        for edge in obj.data.edges:
            edge.select = False
        for polygon in obj.data.polygons:
            polygon.select = polygon.index in index_set
        obj.data.update()

        before = mesh_counts(obj)

        mesh_select_mode("FACE")
        mode_set(obj, "EDIT")
        with object_context(obj):
            bpy.ops.mesh.inset(
                use_boundary=use_boundary,
                use_even_offset=use_even_offset,
                use_relative_offset=use_relative_offset,
                use_edge_rail=use_edge_rail,
                thickness=thickness,
                depth=depth,
                use_outset=use_outset,
                use_select_inset=use_select_inset,
                use_individual=use_individual,
                use_interpolate=use_interpolate,
            )

        mode_set(obj, "OBJECT")
        after = mesh_counts(obj)

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("FACE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "inset_faces",
            "face_indices": indices,
            "thickness": thickness,
            "depth": depth,
            "before": before,
            "after": after,
        }


@register_command
class AddFaceCommand(Command):
    action = "add_face"
    aliases = ("add_faces", "make_face")

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        faces = cmd.get("faces")
        if faces is None:
            vertices = cmd.get("vertices", cmd.get("vertex_indices"))
            faces = [vertices] if vertices else None

        if not faces:
            return {"error": "Missing faces or vertices"}

        face_vertices = []
        for vertices in faces:
            vertex_indices = [int(index) for index in vertices]
            if len(vertex_indices) < 3:
                return {
                    "error": "A face requires at least 3 vertices",
                    "vertices": vertex_indices,
                }

            if len(set(vertex_indices)) != len(vertex_indices):
                return {
                    "error": "Face vertices must be unique",
                    "vertices": vertex_indices,
                }

            face_vertices.append(vertex_indices)

        max_index = len(obj.data.vertices) - 1
        invalid = sorted({
            index
            for vertex_indices in face_vertices
            for index in vertex_indices
            if index < 0 or index > max_index
        })
        if invalid:
            return {
                "error": "Vertex index out of range",
                "object": obj.name,
                "invalid_indices": invalid,
                "valid_range": [0, max_index],
            }

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        before = mesh_counts(obj)
        mesh = obj.data

        import bmesh

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        new_face_indices = []

        for vertex_indices in face_vertices:
            try:
                face = bm.faces.new([bm.verts[index] for index in vertex_indices])
            except ValueError as e:
                bm.free()
                return {
                    "error": str(e),
                    "object": obj.name,
                    "vertices": vertex_indices,
                }
            bm.faces.index_update()
            new_face_indices.append(face.index)

        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        after = mesh_counts(obj)

        index_set = set(new_face_indices)
        for polygon in mesh.polygons:
            polygon.select = polygon.index in index_set

        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("FACE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "add_faces",
            "face_indices": new_face_indices,
            "faces": face_vertices,
            "before": before,
            "after": after,
        }


@register_command
class AddVerticesCommand(Command):
    action = "add_vertices"
    aliases = ("add_vertex",)

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        vertices = cmd.get("vertices", cmd.get("coords"))
        if vertices is None and "co" in cmd:
            vertices = [cmd["co"]]

        if not vertices:
            return {"error": "Missing vertices"}

        coords = []
        for co in vertices:
            if len(co) != 3:
                return {
                    "error": "Vertex coordinate must have 3 components",
                    "coordinate": co,
                }
            coords.append([float(value) for value in co])

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        before = mesh_counts(obj)
        mesh = obj.data

        import bmesh

        bm = bmesh.new()
        bm.from_mesh(mesh)
        new_indices = []

        for co in coords:
            vertex = bm.verts.new(co)
            bm.verts.index_update()
            new_indices.append(vertex.index)

        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        after = mesh_counts(obj)

        index_set = set(new_indices)
        for vertex in mesh.vertices:
            vertex.select = vertex.index in index_set
        for edge in mesh.edges:
            edge.select = False
        for polygon in mesh.polygons:
            polygon.select = False

        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("VERT")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "add_vertices",
            "vertex_indices": new_indices,
            "vertices": coords,
            "before": before,
            "after": after,
        }


@register_command
class AddEdgesCommand(Command):
    action = "add_edges"
    aliases = ("add_edge",)

    def execute(self, cmd):
        obj, error = active_mesh_object(cmd)
        if error:
            return error

        edges = cmd.get("edges")
        if edges is None:
            vertices = cmd.get("vertices")
            edges = [vertices] if vertices else None

        if not edges:
            return {"error": "Missing edges"}

        edge_pairs = []
        for edge in edges:
            if len(edge) != 2:
                return {
                    "error": "Edge requires exactly 2 vertices",
                    "edge": edge,
                }
            v1, v2 = int(edge[0]), int(edge[1])
            if v1 == v2:
                return {
                    "error": "Edge vertices must be different",
                    "edge": [v1, v2],
                }
            edge_pairs.append([v1, v2])

        max_index = len(obj.data.vertices) - 1
        invalid = sorted({
            index
            for edge in edge_pairs
            for index in edge
            if index < 0 or index > max_index
        })
        if invalid:
            return {
                "error": "Vertex index out of range",
                "object": obj.name,
                "invalid_indices": invalid,
                "valid_range": [0, max_index],
            }

        active = bpy.context.view_layer.objects.active
        previous_mode = active.mode if active else "OBJECT"

        if previous_mode != "OBJECT":
            mode_set(active, "OBJECT")

        before = mesh_counts(obj)
        mesh = obj.data

        import bmesh

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        new_indices = []

        for v1, v2 in edge_pairs:
            try:
                edge = bm.edges.new((bm.verts[v1], bm.verts[v2]))
            except ValueError as e:
                bm.free()
                return {
                    "error": str(e),
                    "object": obj.name,
                    "edge": [v1, v2],
                }
            bm.edges.index_update()
            new_indices.append(edge.index)

        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        after = mesh_counts(obj)

        index_set = set(new_indices)
        for vertex in mesh.vertices:
            vertex.select = False
        for edge in mesh.edges:
            edge.select = edge.index in index_set
        for polygon in mesh.polygons:
            polygon.select = False

        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        if cmd.get("enter_edit_mode", True):
            mesh_select_mode("EDGE")
            mode_set(obj, "EDIT")
        elif previous_mode != "OBJECT":
            mode_set(obj, previous_mode)

        return {
            "status": "ok",
            "object": obj.name,
            "operation": "add_edges",
            "edge_indices": new_indices,
            "edges": edge_pairs,
            "before": before,
            "after": after,
        }
