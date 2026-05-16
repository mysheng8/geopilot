bl_info = {
    "name": "Blender MCP",
    "blender": (3, 0, 0),
    "category": "Development",
}

import importlib
import json
import os
import queue
import socket
import sys
import threading
import traceback

import bpy

INIT_CWD = os.getcwd()
ADDON_FILE_DIR = os.path.abspath(os.path.dirname(__file__))
DEV_PROJECT_DIR = os.path.abspath(
    os.environ.get("BLENDER_MCP_DIR", "/Users/yuansheng/geopilot")
)


def find_addon_dir():
    for path in (ADDON_FILE_DIR, INIT_CWD, DEV_PROJECT_DIR):
        command_init = os.path.join(path, "command", "__init__.py")
        if os.path.isfile(command_init):
            return path
    return ADDON_FILE_DIR


ADDON_DIR = find_addon_dir()


def set_addon_cwd():
    os.chdir(ADDON_DIR)
    for path in (ADDON_DIR, DEV_PROJECT_DIR, INIT_CWD, ADDON_FILE_DIR):
        if path and path not in sys.path:
            sys.path.insert(0, path)


set_addon_cwd()

try:
    import command
except ModuleNotFoundError as e:
    if e.name != "command":
        raise
    raise ModuleNotFoundError(
        "No module named 'command'. Make sure the 'command' directory is next to "
        f"blender_mcp_addon.py, set BLENDER_MCP_DIR, or keep the dev project at "
        f"{DEV_PROJECT_DIR!r}. "
        f"addon_dir={ADDON_DIR!r}, init_cwd={INIT_CWD!r}, "
        f"addon_file_dir={ADDON_FILE_DIR!r}, dev_project_dir={DEV_PROJECT_DIR!r}"
    ) from e

command = importlib.reload(command)

HOST = "127.0.0.1"
PORT = 9876

running = False
MAIN_THREAD = threading.current_thread()
REQUEST_QUEUE = queue.Queue()
COMMAND_TIMEOUT = 30.0


def reload_command():
    global command
    set_addon_cwd()
    command = importlib.reload(command)
    result = command.list_commands()
    result["reloaded"] = "command"
    result["cwd"] = os.getcwd()
    result["addon_dir"] = ADDON_DIR
    result["dev_project_dir"] = DEV_PROJECT_DIR
    return result


def execute_command(cmd):
    if cmd.get("action") == "reload_command":
        return reload_command()
    return command.handle(cmd)


def command_timer():
    while True:
        try:
            request = REQUEST_QUEUE.get_nowait()
        except queue.Empty:
            break

        try:
            request["result"] = execute_command(request["cmd"])
        except Exception as e:
            request["result"] = {
                "error": str(e),
                "traceback": traceback.format_exc(),
            }
        finally:
            request["event"].set()

    return 0.05 if running else None


def ensure_command_timer():
    if not bpy.app.timers.is_registered(command_timer):
        bpy.app.timers.register(command_timer, first_interval=0.0)


def execute_command_on_main_thread(cmd):
    if threading.current_thread() is MAIN_THREAD:
        try:
            return execute_command(cmd)
        except Exception as e:
            return {
                "error": str(e),
                "traceback": traceback.format_exc(),
            }

    request = {
        "cmd": cmd,
        "event": threading.Event(),
        "result": None,
    }
    REQUEST_QUEUE.put(request)
    request["event"].wait(COMMAND_TIMEOUT)

    if request["result"] is None:
        return {
            "error": "Command timed out waiting for Blender main thread",
            "timeout_seconds": COMMAND_TIMEOUT,
            "action": cmd.get("action"),
        }

    return request["result"]


def server_loop():
    global running

    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.settimeout(0.5)
    s.bind((HOST, PORT))
    s.listen(1)

    print(f"MCP running on {HOST}:{PORT}")

    while running:
        try:
            conn, _ = s.accept()
        except socket.timeout:
            continue

        try:
            data = conn.recv(65536)
            cmd = json.loads(data.decode("utf-8"))
            result = execute_command_on_main_thread(cmd)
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

    set_addon_cwd()
    running = True
    ensure_command_timer()
    thread = threading.Thread(target=server_loop, daemon=True)
    thread.start()


def stop_server():
    global running
    running = False
    if bpy.app.timers.is_registered(command_timer):
        bpy.app.timers.unregister(command_timer)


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
