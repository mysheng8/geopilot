import bpy

from .base import Query, register_command
from .common import find_viewport, find_viewport_region, object_info, sync_mesh_data, vec


@register_command
class GetSceneInfoQuery(Query):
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
class GetViewportQuery(Query):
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
class GetViewportObjectsQuery(Query):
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
class GetViewportVerticesQuery(Query):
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

            sync_mesh_data(obj)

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


@register_command
class GetViewportEdgesQuery(Query):
    action = "get_viewport_edges"

    def execute(self, cmd):
        _, area, space, region_3d = find_viewport()
        region = find_viewport_region(area)
        edges_by_object = []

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

            sync_mesh_data(obj)

            edges = []
            for edge in obj.data.edges:
                vertex_indices = list(edge.vertices)
                world_vertices = [
                    obj.matrix_world @ obj.data.vertices[index].co
                    for index in vertex_indices
                ]
                world_center = (world_vertices[0] + world_vertices[1]) * 0.5
                item = {
                    "index": edge.index,
                    "vertices": vertex_indices,
                    "co_world": [vec(world_vertex) for world_vertex in world_vertices],
                    "center_world": vec(world_center),
                    "selected": edge.select,
                    "length": float((world_vertices[1] - world_vertices[0]).length),
                }

                if region and region_3d and view3d_utils:
                    center_screen = view3d_utils.location_3d_to_region_2d(
                        region,
                        region_3d,
                        world_center,
                    )
                    item["center_screen"] = vec(center_screen) if center_screen else None
                    item["vertices_screen"] = [
                        vec(screen_location) if screen_location else None
                        for screen_location in (
                            view3d_utils.location_3d_to_region_2d(
                                region,
                                region_3d,
                                world_vertex,
                            )
                            for world_vertex in world_vertices
                        )
                    ]

                edges.append(item)

            edges_by_object.append({
                "object": obj.name,
                "edge_count": len(edges),
                "edges": edges,
            })

        return {
            "status": "ok",
            "object_count": len(edges_by_object),
            "has_screen_coordinates": bool(region and region_3d and view3d_utils),
            "objects": edges_by_object,
        }


@register_command
class GetViewportFacesQuery(Query):
    action = "get_viewport_faces"

    def execute(self, cmd):
        _, area, space, region_3d = find_viewport()
        region = find_viewport_region(area)
        faces_by_object = []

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

            sync_mesh_data(obj)

            faces = []
            for polygon in obj.data.polygons:
                world_center = obj.matrix_world @ polygon.center
                vertex_indices = list(polygon.vertices)
                world_vertices = [
                    obj.matrix_world @ obj.data.vertices[index].co
                    for index in vertex_indices
                ]
                item = {
                    "index": polygon.index,
                    "vertices": vertex_indices,
                    "center_local": vec(polygon.center),
                    "center_world": vec(world_center),
                    "normal_local": vec(polygon.normal),
                    "selected": polygon.select,
                    "area": float(polygon.area),
                }

                if region and region_3d and view3d_utils:
                    center_screen = view3d_utils.location_3d_to_region_2d(
                        region,
                        region_3d,
                        world_center,
                    )
                    item["center_screen"] = vec(center_screen) if center_screen else None
                    item["vertices_screen"] = [
                        vec(screen_location) if screen_location else None
                        for screen_location in (
                            view3d_utils.location_3d_to_region_2d(
                                region,
                                region_3d,
                                world_vertex,
                            )
                            for world_vertex in world_vertices
                        )
                    ]

                faces.append(item)

            faces_by_object.append({
                "object": obj.name,
                "face_count": len(faces),
                "faces": faces,
            })

        return {
            "status": "ok",
            "object_count": len(faces_by_object),
            "has_screen_coordinates": bool(region and region_3d and view3d_utils),
            "objects": faces_by_object,
        }


@register_command
class GetVerticesFromFaceQuery(Query):
    action = "get_vertices_from_face"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        face_index = cmd.get("face_index")
        if face_index is None:
            selected = [polygon.index for polygon in obj.data.polygons if polygon.select]
            if len(selected) == 1:
                face_index = selected[0]
            elif not selected:
                return {"error": "Missing face_index and no selected face found"}
            else:
                return {
                    "error": "Missing face_index and multiple selected faces found",
                    "selected_faces": selected,
                }

        face_index = int(face_index)
        max_index = len(obj.data.polygons) - 1
        if face_index < 0 or face_index > max_index:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "face_index": face_index,
                "valid_range": [0, max_index],
            }

        polygon = obj.data.polygons[face_index]
        vertex_indices = list(polygon.vertices)
        vertices = []
        for vertex_index in vertex_indices:
            vertex = obj.data.vertices[vertex_index]
            world_location = obj.matrix_world @ vertex.co
            vertices.append({
                "index": vertex.index,
                "co_local": vec(vertex.co),
                "co_world": vec(world_location),
                "selected": vertex.select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "face": {
                "index": polygon.index,
                "vertices": vertex_indices,
                "vertex_count": len(vertex_indices),
                "center_local": vec(polygon.center),
                "center_world": vec(obj.matrix_world @ polygon.center),
                "normal_local": vec(polygon.normal),
                "area": float(polygon.area),
                "vertices_info": vertices,
            },
        }


@register_command
class GetFaceNormalQuery(Query):
    action = "get_face_normal"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        face_index = cmd.get("face_index")
        if face_index is None:
            selected = [polygon.index for polygon in obj.data.polygons if polygon.select]
            if len(selected) == 1:
                face_index = selected[0]
            elif not selected:
                return {"error": "Missing face_index and no selected face found"}
            else:
                return {
                    "error": "Missing face_index and multiple selected faces found",
                    "selected_faces": selected,
                }

        face_index = int(face_index)
        max_index = len(obj.data.polygons) - 1
        if face_index < 0 or face_index > max_index:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "face_index": face_index,
                "valid_range": [0, max_index],
            }

        polygon = obj.data.polygons[face_index]
        local_normal = polygon.normal.copy()
        world_normal = obj.matrix_world.to_3x3() @ local_normal
        if world_normal.length > 0.0:
            world_normal.normalize()

        return {
            "status": "ok",
            "object": obj.name,
            "face": {
                "index": polygon.index,
                "normal_local": vec(local_normal),
                "normal_world": vec(world_normal),
                "center_local": vec(polygon.center),
                "center_world": vec(obj.matrix_world @ polygon.center),
            },
        }


@register_command
class GetEdgesFromFaceQuery(Query):
    action = "get_edges_from_face"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        face_index = cmd.get("face_index")
        if face_index is None:
            selected = [polygon.index for polygon in obj.data.polygons if polygon.select]
            if len(selected) == 1:
                face_index = selected[0]
            elif not selected:
                return {"error": "Missing face_index and no selected face found"}
            else:
                return {
                    "error": "Missing face_index and multiple selected faces found",
                    "selected_faces": selected,
                }

        face_index = int(face_index)
        max_index = len(obj.data.polygons) - 1
        if face_index < 0 or face_index > max_index:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "face_index": face_index,
                "valid_range": [0, max_index],
            }

        polygon = obj.data.polygons[face_index]
        vertex_indices = list(polygon.vertices)
        edge_indices = list(polygon.edge_keys)
        edges = []
        for edge_key in edge_indices:
            v1, v2 = edge_key
            vertex_1 = obj.data.vertices[v1]
            vertex_2 = obj.data.vertices[v2]
            world_1 = obj.matrix_world @ vertex_1.co
            world_2 = obj.matrix_world @ vertex_2.co
            edges.append({
                "vertices": [v1, v2],
                "co_local": [vec(vertex_1.co), vec(vertex_2.co)],
                "co_world": [vec(world_1), vec(world_2)],
                "center_local": vec((vertex_1.co + vertex_2.co) * 0.5),
                "center_world": vec((world_1 + world_2) * 0.5),
                "length": float((world_2 - world_1).length),
                "selected": obj.data.edges.find(v1, v2) != -1 and obj.data.edges[obj.data.edges.find(v1, v2)].select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "face": {
                "index": polygon.index,
                "vertices": vertex_indices,
                "edge_count": len(edges),
                "edges": edges,
            },
        }


def collect_face_neighbors(obj, polygon):
    neighbors = {}

    for v1, v2 in polygon.edge_keys:
        edge_index = obj.data.edges.find(v1, v2)
        if edge_index == -1:
            continue

        edge = obj.data.edges[edge_index]
        for linked_face in edge.link_faces:
            if linked_face.index == polygon.index:
                continue

            item = neighbors.setdefault(linked_face.index, {
                "index": linked_face.index,
                "vertices": list(linked_face.vertices),
                "center_local": vec(linked_face.center),
                "center_world": vec(obj.matrix_world @ linked_face.center),
                "normal_local": vec(linked_face.normal),
                "normal_world": vec(obj.matrix_world.to_3x3() @ linked_face.normal),
                "area": float(linked_face.area),
                "selected": linked_face.select,
                "shared_edges": [],
            })
            item["shared_edges"].append({
                "edge_index": edge_index,
                "vertices": [v1, v2],
                "co_local": [vec(obj.data.vertices[v1].co), vec(obj.data.vertices[v2].co)],
                "co_world": [
                    vec(obj.matrix_world @ obj.data.vertices[v1].co),
                    vec(obj.matrix_world @ obj.data.vertices[v2].co),
                ],
                "length": float(
                    (
                        (obj.matrix_world @ obj.data.vertices[v2].co)
                        - (obj.matrix_world @ obj.data.vertices[v1].co)
                    ).length
                ),
            })

    adjacent_faces = sorted(neighbors.values(), key=lambda item: item["index"])
    for item in adjacent_faces:
        item["shared_edge_count"] = len(item["shared_edges"])

    return adjacent_faces


@register_command
class GetEdgeTangentQuery(Query):
    action = "get_edge_tangent"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        edge_index = cmd.get("edge_index")
        if edge_index is None:
            selected = [edge.index for edge in obj.data.edges if edge.select]
            if len(selected) == 1:
                edge_index = selected[0]
            elif not selected:
                return {"error": "Missing edge_index and no selected edge found"}
            else:
                return {
                    "error": "Missing edge_index and multiple selected edges found",
                    "selected_edges": selected,
                }

        edge_index = int(edge_index)
        max_index = len(obj.data.edges) - 1
        if edge_index < 0 or edge_index > max_index:
            return {
                "error": "Edge index out of range",
                "object": obj.name,
                "edge_index": edge_index,
                "valid_range": [0, max_index],
            }

        edge = obj.data.edges[edge_index]
        v1, v2 = edge.vertices
        vertex_1 = obj.data.vertices[v1]
        vertex_2 = obj.data.vertices[v2]

        local_vector = vertex_2.co - vertex_1.co
        world_1 = obj.matrix_world @ vertex_1.co
        world_2 = obj.matrix_world @ vertex_2.co
        world_vector = world_2 - world_1

        local_tangent = local_vector.copy()
        world_tangent = world_vector.copy()
        if local_tangent.length > 0.0:
            local_tangent.normalize()
        if world_tangent.length > 0.0:
            world_tangent.normalize()

        return {
            "status": "ok",
            "object": obj.name,
            "edge": {
                "index": edge.index,
                "vertices": [v1, v2],
                "center_local": vec((vertex_1.co + vertex_2.co) * 0.5),
                "center_world": vec((world_1 + world_2) * 0.5),
                "tangent_local": vec(local_tangent),
                "tangent_world": vec(world_tangent),
                "length": float(world_vector.length),
                "selected": edge.select,
            },
        }


@register_command
class GetVerticesFromEdgeQuery(Query):
    action = "get_vertices_from_edge"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        edge_index = cmd.get("edge_index")
        if edge_index is None:
            selected = [edge.index for edge in obj.data.edges if edge.select]
            if len(selected) == 1:
                edge_index = selected[0]
            elif not selected:
                return {"error": "Missing edge_index and no selected edge found"}
            else:
                return {
                    "error": "Missing edge_index and multiple selected edges found",
                    "selected_edges": selected,
                }

        edge_index = int(edge_index)
        max_index = len(obj.data.edges) - 1
        if edge_index < 0 or edge_index > max_index:
            return {
                "error": "Edge index out of range",
                "object": obj.name,
                "edge_index": edge_index,
                "valid_range": [0, max_index],
            }

        edge = obj.data.edges[edge_index]
        vertex_indices = list(edge.vertices)
        vertices = []
        for vertex_index in vertex_indices:
            vertex = obj.data.vertices[vertex_index]
            world_location = obj.matrix_world @ vertex.co
            vertices.append({
                "index": vertex.index,
                "co_local": vec(vertex.co),
                "co_world": vec(world_location),
                "selected": vertex.select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "edge": {
                "index": edge.index,
                "vertices": vertex_indices,
                "vertex_count": len(vertex_indices),
                "center_local": vec((obj.data.vertices[vertex_indices[0]].co + obj.data.vertices[vertex_indices[1]].co) * 0.5),
                "center_world": vec(
                    (
                        obj.matrix_world @ obj.data.vertices[vertex_indices[0]].co
                        + obj.matrix_world @ obj.data.vertices[vertex_indices[1]].co
                    ) * 0.5
                ),
                "tangent_local": vec((obj.data.vertices[vertex_indices[1]].co - obj.data.vertices[vertex_indices[0]].co).normalized()),
                "tangent_world": vec(
                    (
                        (obj.matrix_world @ obj.data.vertices[vertex_indices[1]].co)
                        - (obj.matrix_world @ obj.data.vertices[vertex_indices[0]].co)
                    ).normalized()
                ),
                "vertices_info": vertices,
                "selected": edge.select,
            },
        }


@register_command
class GetFacesFromEdgeQuery(Query):
    action = "get_faces_from_edge"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        edge_index = cmd.get("edge_index")
        if edge_index is None:
            selected = [edge.index for edge in obj.data.edges if edge.select]
            if len(selected) == 1:
                edge_index = selected[0]
            elif not selected:
                return {"error": "Missing edge_index and no selected edge found"}
            else:
                return {
                    "error": "Missing edge_index and multiple selected edges found",
                    "selected_edges": selected,
                }

        edge_index = int(edge_index)
        max_index = len(obj.data.edges) - 1
        if edge_index < 0 or edge_index > max_index:
            return {
                "error": "Edge index out of range",
                "object": obj.name,
                "edge_index": edge_index,
                "valid_range": [0, max_index],
            }

        edge = obj.data.edges[edge_index]
        linked_faces = list(edge.link_faces)
        faces = []
        for polygon in linked_faces:
            faces.append({
                "index": polygon.index,
                "vertices": list(polygon.vertices),
                "center_local": vec(polygon.center),
                "center_world": vec(obj.matrix_world @ polygon.center),
                "normal_local": vec(polygon.normal),
                "normal_world": vec(obj.matrix_world.to_3x3() @ polygon.normal),
                "area": float(polygon.area),
                "selected": polygon.select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "edge": {
                "index": edge.index,
                "vertices": list(edge.vertices),
                "face_count": len(faces),
                "faces": faces,
                "selected": edge.select,
            },
        }


@register_command
class GetSharedEdgeFromFacesQuery(Query):
    action = "get_shared_edge_from_faces"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        face_indices = cmd.get("face_indices", cmd.get("faces", cmd.get("indices")))
        if face_indices is None:
            face_indices = [polygon.index for polygon in obj.data.polygons if polygon.select]

        face_indices = sorted({int(index) for index in face_indices})
        if len(face_indices) != 2:
            return {
                "error": "Expected exactly two face indices",
                "object": obj.name,
                "face_indices": face_indices,
            }

        max_index = len(obj.data.polygons) - 1
        invalid = sorted(index for index in face_indices if index < 0 or index > max_index)
        if invalid:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "invalid_indices": invalid,
                "valid_range": [0, max_index],
            }

        face_a = obj.data.polygons[face_indices[0]]
        face_b = obj.data.polygons[face_indices[1]]

        edges_a = {tuple(edge_key) for edge_key in face_a.edge_keys}
        edges_b = {tuple(edge_key) for edge_key in face_b.edge_keys}
        shared_keys = sorted(edges_a & edges_b)

        shared_edges = []
        for v1, v2 in shared_keys:
            edge_index = obj.data.edges.find(v1, v2)
            edge = obj.data.edges[edge_index] if edge_index != -1 else None
            vertex_1 = obj.data.vertices[v1]
            vertex_2 = obj.data.vertices[v2]
            world_1 = obj.matrix_world @ vertex_1.co
            world_2 = obj.matrix_world @ vertex_2.co
            shared_edges.append({
                "edge_index": edge_index,
                "vertices": [v1, v2],
                "co_local": [vec(vertex_1.co), vec(vertex_2.co)],
                "co_world": [vec(world_1), vec(world_2)],
                "center_local": vec((vertex_1.co + vertex_2.co) * 0.5),
                "center_world": vec((world_1 + world_2) * 0.5),
                "length": float((world_2 - world_1).length),
                "selected": edge.select if edge else False,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "faces": face_indices,
            "shared_edge_count": len(shared_edges),
            "shared_edges": shared_edges,
        }


@register_command
class GetAdjacentFacesFromFaceQuery(Query):
    action = "get_adjacent_faces_from_face"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        face_index = cmd.get("face_index")
        if face_index is None:
            selected = [polygon.index for polygon in obj.data.polygons if polygon.select]
            if len(selected) == 1:
                face_index = selected[0]
            elif not selected:
                return {"error": "Missing face_index and no selected face found"}
            else:
                return {
                    "error": "Missing face_index and multiple selected faces found",
                    "selected_faces": selected,
                }

        face_index = int(face_index)
        max_index = len(obj.data.polygons) - 1
        if face_index < 0 or face_index > max_index:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "face_index": face_index,
                "valid_range": [0, max_index],
            }

        polygon = obj.data.polygons[face_index]
        adjacent_faces = collect_face_neighbors(obj, polygon)

        return {
            "status": "ok",
            "object": obj.name,
            "face": {
                "index": polygon.index,
                "vertices": list(polygon.vertices),
                "adjacent_face_count": len(adjacent_faces),
                "adjacent_faces": adjacent_faces,
            },
        }


@register_command
class GetFaceNeighborsQuery(Query):
    action = "get_face_neighbors"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        face_index = cmd.get("face_index")
        if face_index is None:
            selected = [polygon.index for polygon in obj.data.polygons if polygon.select]
            if len(selected) == 1:
                face_index = selected[0]
            elif not selected:
                return {"error": "Missing face_index and no selected face found"}
            else:
                return {
                    "error": "Missing face_index and multiple selected faces found",
                    "selected_faces": selected,
                }

        face_index = int(face_index)
        max_index = len(obj.data.polygons) - 1
        if face_index < 0 or face_index > max_index:
            return {
                "error": "Face index out of range",
                "object": obj.name,
                "face_index": face_index,
                "valid_range": [0, max_index],
            }

        polygon = obj.data.polygons[face_index]
        neighbors = collect_face_neighbors(obj, polygon)

        return {
            "status": "ok",
            "object": obj.name,
            "face": {
                "index": polygon.index,
                "vertices": list(polygon.vertices),
                "neighbor_count": len(neighbors),
                "neighbors": neighbors,
            },
        }


def opposite_edge_in_quad(obj, polygon, edge_index):
    if len(polygon.vertices) != 4:
        return None

    edge = obj.data.edges[edge_index]
    edge_vertices = set(edge.vertices)
    opposite_candidates = []

    for v1, v2 in polygon.edge_keys:
        if {v1, v2}.isdisjoint(edge_vertices):
            candidate_index = obj.data.edges.find(v1, v2)
            if candidate_index != -1:
                opposite_candidates.append(candidate_index)

    if len(opposite_candidates) != 1:
        return None

    return opposite_candidates[0]


def traverse_edge_ring_direction(obj, start_edge_index, start_face_index, max_steps=1024):
    chain = []
    current_edge_index = start_edge_index
    current_face_index = start_face_index
    visited_edges = set()

    while True:
        if current_edge_index in visited_edges:
            break

        visited_edges.add(current_edge_index)
        edge = obj.data.edges[current_edge_index]
        face = obj.data.polygons[current_face_index]
        chain.append({
            "edge_index": current_edge_index,
            "face_index": current_face_index,
            "vertices": list(edge.vertices),
            "face_vertices": list(face.vertices),
            "selected": edge.select,
            "edge_count_on_face": len(face.vertices),
        })

        if len(chain) >= max_steps:
            break

        opposite_edge_index = opposite_edge_in_quad(obj, face, current_edge_index)
        if opposite_edge_index is None:
            break

        opposite_edge = obj.data.edges[opposite_edge_index]
        next_faces = [linked_face.index for linked_face in opposite_edge.link_faces if linked_face.index != current_face_index]
        if len(next_faces) != 1:
            break

        current_edge_index = opposite_edge_index
        current_face_index = next_faces[0]

    return chain


@register_command
class GetEdgeRingQuery(Query):
    action = "get_edge_ring"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        edge_index = cmd.get("edge_index")
        if edge_index is None:
            selected = [edge.index for edge in obj.data.edges if edge.select]
            if len(selected) == 1:
                edge_index = selected[0]
            elif not selected:
                return {"error": "Missing edge_index and no selected edge found"}
            else:
                return {
                    "error": "Missing edge_index and multiple selected edges found",
                    "selected_edges": selected,
                }

        edge_index = int(edge_index)
        max_index = len(obj.data.edges) - 1
        if edge_index < 0 or edge_index > max_index:
            return {
                "error": "Edge index out of range",
                "object": obj.name,
                "edge_index": edge_index,
                "valid_range": [0, max_index],
            }

        edge = obj.data.edges[edge_index]
        linked_faces = [face.index for face in edge.link_faces]
        if not linked_faces:
            return {
                "status": "ok",
                "object": obj.name,
                "edge": {
                    "index": edge.index,
                    "vertices": list(edge.vertices),
                    "ring_edge_count": 0,
                    "ring_edge_indices": [],
                    "ring_edges": [],
                    "branches": [],
                    "selected": edge.select,
                    "message": "Edge is loose; no ring can be traced",
                },
            }

        branches = [traverse_edge_ring_direction(obj, edge.index, face_index) for face_index in linked_faces[:2]]

        ordered_edge_indices = []
        seen = set()
        if branches:
            for item in reversed(branches[0][1:]):
                if item["edge_index"] not in seen:
                    ordered_edge_indices.append(item["edge_index"])
                    seen.add(item["edge_index"])

            for item in branches[0]:
                if item["edge_index"] not in seen:
                    ordered_edge_indices.append(item["edge_index"])
                    seen.add(item["edge_index"])

            if len(branches) > 1:
                for item in branches[1][1:]:
                    if item["edge_index"] not in seen:
                        ordered_edge_indices.append(item["edge_index"])
                        seen.add(item["edge_index"])

        ring_edges = []
        for ring_edge_index in ordered_edge_indices:
            ring_edge = obj.data.edges[ring_edge_index]
            v1, v2 = ring_edge.vertices
            vertex_1 = obj.data.vertices[v1]
            vertex_2 = obj.data.vertices[v2]
            world_1 = obj.matrix_world @ vertex_1.co
            world_2 = obj.matrix_world @ vertex_2.co
            ring_edges.append({
                "edge_index": ring_edge.index,
                "vertices": [v1, v2],
                "co_local": [vec(vertex_1.co), vec(vertex_2.co)],
                "co_world": [vec(world_1), vec(world_2)],
                "center_local": vec((vertex_1.co + vertex_2.co) * 0.5),
                "center_world": vec((world_1 + world_2) * 0.5),
                "length": float((world_2 - world_1).length),
                "selected": ring_edge.select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "edge": {
                "index": edge.index,
                "vertices": list(edge.vertices),
                "ring_edge_count": len(ring_edges),
                "ring_edge_indices": ordered_edge_indices,
                "ring_edges": ring_edges,
                "branches": branches,
                "selected": edge.select,
            },
        }


@register_command
class GetBoundaryEdgesQuery(Query):
    action = "get_boundary_edges"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        boundary_edges = []
        for edge in obj.data.edges:
            if len(edge.link_faces) != 1:
                continue

            v1, v2 = edge.vertices
            vertex_1 = obj.data.vertices[v1]
            vertex_2 = obj.data.vertices[v2]
            world_1 = obj.matrix_world @ vertex_1.co
            world_2 = obj.matrix_world @ vertex_2.co
            linked_face = edge.link_faces[0]
            boundary_edges.append({
                "edge_index": edge.index,
                "vertices": [v1, v2],
                "face_index": linked_face.index,
                "co_local": [vec(vertex_1.co), vec(vertex_2.co)],
                "co_world": [vec(world_1), vec(world_2)],
                "center_local": vec((vertex_1.co + vertex_2.co) * 0.5),
                "center_world": vec((world_1 + world_2) * 0.5),
                "length": float((world_2 - world_1).length),
                "selected": edge.select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "boundary_edge_count": len(boundary_edges),
            "boundary_edges": boundary_edges,
        }


def build_boundary_loops(obj):
    boundary_edges = {}
    vertex_to_edges = {}

    for edge in obj.data.edges:
        if len(edge.link_faces) != 1:
            continue

        v1, v2 = tuple(edge.vertices)
        boundary_edges[edge.index] = (v1, v2)
        vertex_to_edges.setdefault(v1, set()).add(edge.index)
        vertex_to_edges.setdefault(v2, set()).add(edge.index)

    unused_edges = set(boundary_edges)
    loops = []

    while unused_edges:
        start_edge_index = unused_edges.pop()
        start_v1, start_v2 = boundary_edges[start_edge_index]

        degree_v1 = len(vertex_to_edges.get(start_v1, ()))
        degree_v2 = len(vertex_to_edges.get(start_v2, ()))

        if degree_v1 <= degree_v2:
            start_vertex = start_v1
            next_vertex = start_v2
        else:
            start_vertex = start_v2
            next_vertex = start_v1

        if degree_v1 == 1 and degree_v2 != 1:
            start_vertex, next_vertex = start_v1, start_v2
        elif degree_v2 == 1 and degree_v1 != 1:
            start_vertex, next_vertex = start_v2, start_v1

        loop_vertices = [start_vertex, next_vertex]
        loop_edges = [start_edge_index]
        loop_faces = set()
        edge_lengths = []

        start_face_index = obj.data.edges[start_edge_index].link_faces[0].index
        loop_faces.add(start_face_index)

        previous_vertex = start_vertex
        current_vertex = next_vertex

        while True:
            candidate_edges = [
                edge_index
                for edge_index in vertex_to_edges.get(current_vertex, ())
                if edge_index in unused_edges
            ]

            if not candidate_edges:
                closed = current_vertex == start_vertex
                break

            next_edge_index = None
            for edge_index in candidate_edges:
                v_a, v_b = boundary_edges[edge_index]
                if v_a != previous_vertex and v_b != previous_vertex:
                    next_edge_index = edge_index
                    break
            if next_edge_index is None:
                next_edge_index = candidate_edges[0]

            unused_edges.discard(next_edge_index)
            loop_edges.append(next_edge_index)

            v_a, v_b = boundary_edges[next_edge_index]
            if v_a == current_vertex:
                next_vertex = v_b
            elif v_b == current_vertex:
                next_vertex = v_a
            else:
                closed = False
                break

            loop_vertices.append(next_vertex)
            loop_faces.add(obj.data.edges[next_edge_index].link_faces[0].index)

            previous_vertex = current_vertex
            current_vertex = next_vertex

            if current_vertex == start_vertex:
                closed = True
                break

        for edge_index in loop_edges:
            v1, v2 = boundary_edges[edge_index]
            world_1 = obj.matrix_world @ obj.data.vertices[v1].co
            world_2 = obj.matrix_world @ obj.data.vertices[v2].co
            edge_lengths.append(float((world_2 - world_1).length))

        loops.append({
            "closed": closed,
            "edge_indices": loop_edges,
            "vertex_indices": loop_vertices,
            "face_indices": sorted(loop_faces),
            "edge_count": len(loop_edges),
            "vertex_count": len(loop_vertices),
            "length": float(sum(edge_lengths)),
        })

    loops.sort(key=lambda item: item["edge_count"], reverse=True)
    return loops


@register_command
class GetBoundaryLoopsQuery(Query):
    action = "get_boundary_loops"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        loops = build_boundary_loops(obj)
        open_loops = [loop for loop in loops if not loop["closed"]]

        return {
            "status": "ok",
            "object": obj.name,
            "loop_count": len(loops),
            "closed_loop_count": len(loops) - len(open_loops),
            "open_loop_count": len(open_loops),
            "loops": loops,
        }


@register_command
class GetNonManifoldEdgesQuery(Query):
    action = "get_non_manifold_edges"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        non_manifold_edges = []
        for edge in obj.data.edges:
            face_count = len(edge.link_faces)
            if face_count == 2 and edge.is_manifold:
                continue

            v1, v2 = edge.vertices
            vertex_1 = obj.data.vertices[v1]
            vertex_2 = obj.data.vertices[v2]
            world_1 = obj.matrix_world @ vertex_1.co
            world_2 = obj.matrix_world @ vertex_2.co
            non_manifold_edges.append({
                "edge_index": edge.index,
                "vertices": [v1, v2],
                "co_local": [vec(vertex_1.co), vec(vertex_2.co)],
                "co_world": [vec(world_1), vec(world_2)],
                "center_local": vec((vertex_1.co + vertex_2.co) * 0.5),
                "center_world": vec((world_1 + world_2) * 0.5),
                "length": float((world_2 - world_1).length),
                "face_count": face_count,
                "is_manifold": bool(edge.is_manifold),
                "is_boundary": face_count == 1,
                "is_loose": face_count == 0,
                "selected": edge.select,
            })

        return {
            "status": "ok",
            "object": obj.name,
            "non_manifold_edge_count": len(non_manifold_edges),
            "non_manifold_edges": non_manifold_edges,
        }


@register_command
class ValidateMeshTopologyQuery(Query):
    action = "validate_mesh_topology"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        edge_use_count = {vertex.index: 0 for vertex in obj.data.vertices}
        for edge in obj.data.edges:
            v1, v2 = edge.vertices
            edge_use_count[v1] += 1
            edge_use_count[v2] += 1

        isolated_vertices = []
        duplicate_groups = {}
        for vertex in obj.data.vertices:
            if edge_use_count[vertex.index] == 0:
                isolated_vertices.append({
                    "index": vertex.index,
                    "co_local": vec(vertex.co),
                    "co_world": vec(obj.matrix_world @ vertex.co),
                    "selected": vertex.select,
                })

            key = tuple(round(coord, 6) for coord in vertex.co)
            duplicate_groups.setdefault(key, []).append(vertex.index)

        duplicate_vertices = [
            {
                "co_local": list(key),
                "vertex_indices": indices,
            }
            for key, indices in duplicate_groups.items()
            if len(indices) > 1
        ]

        boundary_edges = []
        non_manifold_edges = []
        loose_edges = []
        for edge in obj.data.edges:
            v1, v2 = edge.vertices
            vertex_1 = obj.data.vertices[v1]
            vertex_2 = obj.data.vertices[v2]
            world_1 = obj.matrix_world @ vertex_1.co
            world_2 = obj.matrix_world @ vertex_2.co
            item = {
                "edge_index": edge.index,
                "vertices": [v1, v2],
                "co_local": [vec(vertex_1.co), vec(vertex_2.co)],
                "co_world": [vec(world_1), vec(world_2)],
                "length": float((world_2 - world_1).length),
                "selected": edge.select,
                "face_count": len(edge.link_faces),
            }

            if len(edge.link_faces) == 0:
                loose_edges.append(item)
            elif len(edge.link_faces) == 1:
                boundary_edges.append(item)
            elif len(edge.link_faces) > 2 or not edge.is_manifold:
                non_manifold_edges.append(item)

        degenerate_faces = []
        for polygon in obj.data.polygons:
            vertices = list(polygon.vertices)
            if len(set(vertices)) < 3 or polygon.area <= 0.0:
                degenerate_faces.append({
                    "face_index": polygon.index,
                    "vertices": vertices,
                    "area": float(polygon.area),
                    "selected": polygon.select,
                })

        return {
            "status": "ok",
            "object": obj.name,
            "summary": {
                "vertices": len(obj.data.vertices),
                "edges": len(obj.data.edges),
                "faces": len(obj.data.polygons),
                "isolated_vertex_count": len(isolated_vertices),
                "boundary_edge_count": len(boundary_edges),
                "loose_edge_count": len(loose_edges),
                "non_manifold_edge_count": len(non_manifold_edges),
                "degenerate_face_count": len(degenerate_faces),
                "duplicate_vertex_group_count": len(duplicate_vertices),
            },
            "isolated_vertices": isolated_vertices,
            "boundary_edges": boundary_edges,
            "loose_edges": loose_edges,
            "non_manifold_edges": non_manifold_edges,
            "degenerate_faces": degenerate_faces,
            "duplicate_vertices": duplicate_vertices,
        }


@register_command
class GetVertexValenceQuery(Query):
    action = "get_vertex_valence"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        vertex_index = cmd.get("vertex_index")
        if vertex_index is None:
            selected = [vertex.index for vertex in obj.data.vertices if vertex.select]
            if len(selected) == 1:
                vertex_index = selected[0]
            elif not selected:
                return {"error": "Missing vertex_index and no selected vertex found"}
            else:
                return {
                    "error": "Missing vertex_index and multiple selected vertices found",
                    "selected_vertices": selected,
                }

        vertex_index = int(vertex_index)
        max_index = len(obj.data.vertices) - 1
        if vertex_index < 0 or vertex_index > max_index:
            return {
                "error": "Vertex index out of range",
                "object": obj.name,
                "vertex_index": vertex_index,
                "valid_range": [0, max_index],
            }

        vertex = obj.data.vertices[vertex_index]
        connected_edges = [edge.index for edge in obj.data.edges if vertex_index in edge.vertices]
        connected_faces = sorted({
            polygon.index
            for polygon in obj.data.polygons
            if vertex_index in polygon.vertices
        })

        return {
            "status": "ok",
            "object": obj.name,
            "vertex": {
                "index": vertex.index,
                "co_local": vec(vertex.co),
                "co_world": vec(obj.matrix_world @ vertex.co),
                "selected": vertex.select,
                "valence": len(connected_edges),
                "edge_indices": connected_edges,
                "face_indices": connected_faces,
            },
        }


@register_command
class GetConnectedComponentsQuery(Query):
    action = "get_connected_components"

    def execute(self, cmd):
        obj_name = cmd.get("object") or cmd.get("obj_name")
        if not obj_name:
            return {"error": "Missing object"}

        obj = bpy.data.objects.get(obj_name)
        if not obj:
            return {"error": f"Object not found: {obj_name}"}

        if obj.type != "MESH":
            return {"error": f"Object is not a mesh: {obj_name}"}

        sync_mesh_data(obj)

        adjacency = {vertex.index: set() for vertex in obj.data.vertices}
        for edge in obj.data.edges:
            v1, v2 = edge.vertices
            adjacency[v1].add(v2)
            adjacency[v2].add(v1)

        visited = set()
        components = []

        for vertex in obj.data.vertices:
            if vertex.index in visited:
                continue

            stack = [vertex.index]
            vertex_indices = []
            edge_indices = set()
            face_indices = set()

            while stack:
                current = stack.pop()
                if current in visited:
                    continue

                visited.add(current)
                vertex_indices.append(current)

                for neighbor in adjacency[current]:
                    edge_index = obj.data.edges.find(current, neighbor)
                    if edge_index != -1:
                        edge_indices.add(edge_index)
                    if neighbor not in visited:
                        stack.append(neighbor)

            vertex_set = set(vertex_indices)
            for edge in obj.data.edges:
                if edge.vertices[0] in vertex_set and edge.vertices[1] in vertex_set:
                    edge_indices.add(edge.index)

            for polygon in obj.data.polygons:
                if any(vertex in vertex_set for vertex in polygon.vertices):
                    face_indices.add(polygon.index)

            component_vertices = [obj.data.vertices[index] for index in sorted(vertex_indices)]
            min_corner = [min(vertex.co[i] for vertex in component_vertices) for i in range(3)]
            max_corner = [max(vertex.co[i] for vertex in component_vertices) for i in range(3)]

            components.append({
                "vertex_indices": sorted(vertex_indices),
                "edge_indices": sorted(edge_indices),
                "face_indices": sorted(face_indices),
                "vertex_count": len(vertex_indices),
                "edge_count": len(edge_indices),
                "face_count": len(face_indices),
                "bounds_local": {
                    "min": vec(min_corner),
                    "max": vec(max_corner),
                },
            })

        components.sort(key=lambda item: item["vertex_count"], reverse=True)

        return {
            "status": "ok",
            "object": obj.name,
            "component_count": len(components),
            "components": components,
        }
