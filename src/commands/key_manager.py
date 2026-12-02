from src.commands.base import BaseCommandManager

class KeyManager(BaseCommandManager):
    def _type(self, key) -> bytes:
        return b"+" + self.db.get_type(key).value + b"\r\n"

    def type(self, data):
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            pass
