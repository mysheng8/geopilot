from .base import COMMANDS, Query, register_command


@register_command
class PingQuery(Query):
    action = "ping"

    def execute(self, cmd):
        return {"status": "ok"}


@register_command
class ListCommandsQuery(Query):
    action = "list_commands"

    def execute(self, cmd):
        by_type = {
            "command": [],
            "query": [],
        }
        for action, command in COMMANDS.items():
            by_type.setdefault(command.command_type, []).append(action)

        return {
            "status": "ok",
            "commands": sorted(COMMANDS.keys()),
            "by_type": {
                key: sorted(value)
                for key, value in by_type.items()
            },
        }
