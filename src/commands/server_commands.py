from src.commands.base import BaseCommandManager

class ServerManger(BaseCommandManager):
    def echo(self, data):
        message = data[1]
        return self.utils.bulk_string(message)

    def ping(self):
        return b"+OK\r\n"
