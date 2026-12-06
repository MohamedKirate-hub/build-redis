from src.commands.base import BaseCommandManager

class ServerManger(BaseCommandManager):
    def echo(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            message = data[1]
            return self.utils.bulk_string(message)

    def ping(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            return b"+PONG\r\n"

    def info(self, data) -> bytes:
        parameter = data[1]
        role = self.metadata.role
        if parameter == "replication":
            return self.utils.bulk_string(f"role:{role}")

    def execute(self, command, args) -> bytes:
        handler = {
            "ECHO": self.echo,
            "PING": self.ping,
            "INFO": self.info,
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)
