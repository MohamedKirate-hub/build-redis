from src.commands.key_manager import KeyManager
from src.commands.server_commands import ServerManger
from src.commands.string_commands import StringManager
from src.commands.list_commands import ListManager
from src.commands.stream_commands import StreamManager
from src.commands.transaction_commands import TransactionManager


class CommandManager:
    def __init__(self, conn, address, database, clients_db, metadata):
        self.string_manger = StringManager(conn, address, database, clients_db, metadata)
        self.key_manger = KeyManager(conn, address, database, clients_db, metadata)
        self.server_manager = ServerManger(conn, address, database, clients_db, metadata)
        self.list_manager = ListManager(conn, address, database, clients_db, metadata)
        self.stream_manger = StreamManager(conn, address, database, clients_db, metadata)
        self.transaction_manager = TransactionManager(conn, address, database, clients_db, metadata)

        self.commands = {
            "INCR": self.string_manger,
            "GET": self.string_manger,
            "SET": self.string_manger,

            "TYPE": self.key_manger,

            "ECHO": self.server_manager,
            "PING": self.server_manager,
            "INFO": self.server_manager,

            "RPUSH": self.list_manager,
            "LPUSH": self.list_manager,
            "LPOP": self.list_manager,
            "LLEN": self.list_manager,
            "LRANGE": self.list_manager,
            "BLPOP": self.list_manager,

            "XADD": self.stream_manger,
            "XRANGE": self.stream_manger,
            "XREAD": self.stream_manger,

            "MULTI": self.transaction_manager,
            "EXEC": self.transaction_manager,
            "DISCARD": self.transaction_manager,
            "WATCH": self.transaction_manager,
            "UNWATCH": self.transaction_manager,
        }

    def execute(self, command, args) -> bytes | None:
        manager = self.commands.get(command)
        if manager is None:
            return None
        return manager.execute(command, args)
    
