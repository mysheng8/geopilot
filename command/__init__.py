import importlib
import pkgutil
import sys

from .base import COMMANDS, clear_commands

SKIP_MODULES = {"base", "common"}


def load_all_commands():
    clear_commands()

    loaded = []
    for module_info in pkgutil.iter_modules(__path__):
        name = module_info.name
        if name.startswith("_") or name in SKIP_MODULES:
            continue

        module_name = f"{__name__}.{name}"
        if module_name in sys.modules:
            importlib.reload(sys.modules[module_name])
        else:
            importlib.import_module(module_name)

        loaded.append(module_name)

    return {
        "status": "ok",
        "loaded_modules": loaded,
        "commands": sorted(COMMANDS.keys()),
    }


def reload_all_commands():
    return load_all_commands()


def list_commands():
    return {
        "status": "ok",
        "commands": sorted(COMMANDS.keys()),
    }


def handle(cmd):
    action = cmd.get("action")
    command = COMMANDS.get(action)

    if not command:
        return {"error": f"unknown action: {action}"}

    return command.execute(cmd)


load_all_commands()
