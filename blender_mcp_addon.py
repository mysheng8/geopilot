bl_info = {
    "name": "Blender MCP",
    "blender": (3, 0, 0),
    "category": "Development",
}

import importlib
import json
import os
import socket
import sys
import threading
import traceback

import bpy

ADDON_DIR = os.path.dirname(__file__)
if ADDON_DIR not in sys.path:
    sys.path.append(ADDON_DIR)

import command

command = importlib.reload(command)

HOST = "127.0.0.1"
PORT = 9876

running = False


def reload_command():
    global command
    command = importlib.reload(command)
    result = command.list_commands()
    result["reloaded"] = "command"
    return result


def server_loop():
    global running

    s = socket.socket()
    s.bind((HOST, PORT))
    s.listen(1)

    print(f"MCP running on {HOST}:{PORT}")

    while running:
        conn, _ = s.accept()
        try:
            data = conn.recv(65536)
            cmd = json.loads(data.decode("utf-8"))

            if cmd.get("action") == "reload_command":
                result = reload_command()
            else:
                result = command.handle(cmd)
        except Exception as e:
            result = {
                "error": str(e),
                "traceback": traceback.format_exc(),
            }
        finally:
            conn.send(json.dumps(result).encode("utf-8"))
            conn.close()

    s.close()


def start_server():
    global running
    if running:
        return

    running = True
    thread = threading.Thread(target=server_loop, daemon=True)
    thread.start()


def stop_server():
    global running
    running = False


class MCP_OT_Start(bpy.types.Operator):
    bl_idname = "mcp.start"
    bl_label = "Start MCP"

    def execute(self, context):
        start_server()
        return {'FINISHED'}


class MCP_OT_Stop(bpy.types.Operator):
    bl_idname = "mcp.stop"
    bl_label = "Stop MCP"

    def execute(self, context):
        stop_server()
        return {'FINISHED'}


class MCP_PT_Panel(bpy.types.Panel):
    bl_label = "MCP Server"
    bl_idname = "MCP_PT_PANEL"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "MCP"

    def draw(self, context):
        layout = self.layout
        layout.operator("mcp.start")
        layout.operator("mcp.stop")


def register():
    bpy.utils.register_class(MCP_OT_Start)
    bpy.utils.register_class(MCP_OT_Stop)
    bpy.utils.register_class(MCP_PT_Panel)


def unregister():
    stop_server()
    bpy.utils.unregister_class(MCP_OT_Start)
    bpy.utils.unregister_class(MCP_OT_Stop)
    bpy.utils.unregister_class(MCP_PT_Panel)
