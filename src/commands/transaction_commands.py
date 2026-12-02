from src.commands.base import BaseCommandManager

class TransactionManager(BaseCommandManager):
    def multi(self) -> bytes:
        if not self.clients_db._is_active(self.address):
            self.clients_db.activate(self.address)
        return b"+OK\r\n"

    def exec(self) -> bytes:
        if not self.clients_db.is_active(self.address):
            return b"-ERR EXEC without MULTI\r\n"
        commands = self.clients_db.get_queue(self.address)
        self.clients_db.deactivate(self.address)
