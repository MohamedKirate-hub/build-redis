from src.commands.base import BaseCommandManager

class KeyManager(BaseCommandManager):
    def _type(self, key) -> bytes:
        return b"+" + str(self.db.get_type(key).value).encode() + b"\r\n"

    def type(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            return self._type(key)
    def execute(self, command, args) -> bytes:
        handler = {
            "TYPE": self.type
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)
