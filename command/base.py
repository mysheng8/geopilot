COMMANDS = {}


class Command:
    action = None
    aliases = ()
    command_type = "command"

    def execute(self, cmd):
        raise NotImplementedError


class Query(Command):
    command_type = "query"


def clear_commands():
    COMMANDS.clear()


def register_command(command_cls):
    if not issubclass(command_cls, Command):
        raise TypeError(f"{command_cls.__name__} must inherit from Command")

    if not command_cls.action:
        raise ValueError(f"{command_cls.__name__} must define action")

    if command_cls.command_type not in {"command", "query"}:
        raise ValueError(f"{command_cls.__name__} has unknown command_type: {command_cls.command_type}")

    command = command_cls()
    names = [command_cls.action, *command_cls.aliases]

    for name in names:
        if name in COMMANDS:
            raise ValueError(f"Duplicate command action: {name}")
        COMMANDS[name] = command

    return command_cls
