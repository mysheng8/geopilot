COMMANDS = {}


class Command:
    action = None
    aliases = ()

    def execute(self, cmd):
        raise NotImplementedError


def clear_commands():
    COMMANDS.clear()


def register_command(command_cls):
    if not issubclass(command_cls, Command):
        raise TypeError(f"{command_cls.__name__} must inherit from Command")

    if not command_cls.action:
        raise ValueError(f"{command_cls.__name__} must define action")

    command = command_cls()
    names = [command_cls.action, *command_cls.aliases]

    for name in names:
        if name in COMMANDS:
            raise ValueError(f"Duplicate command action: {name}")
        COMMANDS[name] = command

    return command_cls
