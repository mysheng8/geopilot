from .base import COMMANDS, Command, register_command


@register_command
class PingCommand(Command):
    action = "ping"

    def execute(self, cmd):
        return {"status": "ok"}


@register_command
class ListCommandsCommand(Command):
    action = "list_commands"

    def execute(self, cmd):
        return {
            "status": "ok",
            "commands": sorted(COMMANDS.keys()),
        }
