from src.commands.base import BaseCommandManager

class TransactionManager(BaseCommandManager):
    def _exec_manager(self, command, args):
        pass

    def multi(self, data) -> bytes:
        if not self.clients_db._is_active(self.address):
            self.clients_db.activate(self.address)
        return b"+OK\r\n"

    def exec(self, data) -> bytes:
        if not self.clients_db.is_active(self.address):
            print("i'm here")
            return b"-ERR EXEC without MULTI\r\n"
        commands = self.clients_db.get_queue(self.address)
        res = []
        for command in commands:
            pass

        self.clients_db.deactivate(self.address)
        return b"*0\r\n"

    def execute(self, command, args) -> bytes:
        handler = {
            "MULTI": self.multi,
            "EXEC": self.exec,
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)

