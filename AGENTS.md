# Project Notes

This is a Blender MCP project. The goal is to let an AI operate Blender in a way that resembles a human 3D modeler: inspect the scene, create and modify geometry, assign materials, simplify meshes, and export generated 3D models.

## Current Structure

- `blender_mcp.py`: standalone Blender-side TCP server with the broader command set.
- `blender_mcp_addon.py`: Blender add-on wrapper with the 3D View panel, server lifecycle, socket handling, and `reload_command`.
- `client.py`: local CLI for sending JSON commands to the add-on server on `127.0.0.1:9876`.
- `command/`: dynamically loaded command package. Commands inherit from `command.base.Command` and register with `@register_command`.
- `command/common.py`: shared serialization and viewport helpers.

Runtime files are intended to run inside Blender's Python environment because they import `bpy`.

## Development Direction

- Prefer expanding the command protocol around concrete modeling actions: create primitives, transform objects, edit mesh data, assign materials, add modifiers, inspect scene state, and export assets.
- Keep command inputs and outputs JSON-serializable.
- Return structured error responses instead of raising uncaught exceptions across the socket boundary.
- Preserve names, object references, and scene state in responses so the caller can plan multi-step edits.
- Design new actions as small, composable modeling operations instead of one-off prompt-specific scripts.
- Add new add-on commands as modules under `command/`; avoid putting command implementation back into `blender_mcp_addon.py`.
- Each command module should define one or more `Command` subclasses and decorate them with `@register_command`.
- Use `client.py` for local socket tests instead of hand-writing one-off socket snippets.

## Command Pattern

New command modules should live under `command/`. Files named `base.py`, `common.py`, or starting with `_` are skipped by the dynamic loader.

Example:

```python
from .base import Command, register_command


@register_command
class MyCommand(Command):
    action = "my_action"

    def execute(self, cmd):
        return {"status": "ok"}
```

After editing files under `command/`, call:

```bash
python3 client.py reload_command
```

## Blender Constraints

- Run runtime checks inside Blender, not with system Python.
- Avoid introducing dependencies that are unavailable in Blender's bundled Python unless the setup instructions are updated.
- Blender API calls that change selection or active objects should restore or explicitly report the resulting active object when practical.
- Long-running operations should be added carefully because socket requests are handled synchronously today.

## Known Issues

- `blender_mcp.py` currently has a stray `EOF` token at the end of the file. Remove it before running the standalone server.
- The standalone server and the add-on server both bind to `127.0.0.1:9876`; only one can run at a time.
- `blender_mcp_addon.py` and `blender_mcp.py` still have separate protocol implementations; the add-on command package is the preferred path for new work.

## Verification

Useful smoke tests after changes:

- Load `blender_mcp_addon.py` as a Blender add-on and start the MCP server from the MCP panel.
- Run `python3 client.py ping`.
- Run `python3 client.py list_commands` to inspect dynamically loaded add-on commands.
- Run `python3 client.py reload_command` after editing files under `command/`.
- Run `python3 client.py get_viewport_vertices` to inspect visible mesh vertices.
- Send `{"action": "scene_info"}` to the standalone server.
- Create a primitive, assign a material, run `scene_info`, and export a GLB.
