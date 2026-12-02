from src.commands.key_manager import KeyManager
from src.commands.server_commands import ServerManger
from src.commands.string_commands import StringManager
from src.commands.list_commands import ListManager
from src.commands.stream_commands import StreamManager
from src.commands.transaction_commands import TransactionManager


class CommandManager:
    def __init__(self, conn, address, database, clients_db):
        self.string_manger = StringManager(conn, address, database, clients_db)
        self.key_manger = KeyManager(conn, address, database, clients_db)
        self.server_manager = ServerManger(conn, address, database, clients_db)
        self.list_manager = ListManager(conn, address, database, clients_db)
        self.stream_manger = StreamManager(conn, address, database, clients_db)
        self.transaction_manager = TransactionManager(conn, address, database, clients_db)

        self.commands = {
            "INCR": self.string_manger.incr,
            "GET": self.string_manger.get,
            "SET": self.string_manger.set, # TODO complete set,

            "TYPE": self.key_manger.type,

            "ECHO": self.server_manager.echo,
            "PING": self.server_manager.ping,

            "RPUSH": self.list_manager.rpush,
            "LPUSH": self.list_manager.lpush,
            "LPOP": self.list_manager.lpop,
            "LLEN": self.list_manager.llen,
            "LRANGE": self.list_manager.lrange,
            "BLPOP": self.list_manager.blpop,

            "XADD": self.stream_manger.xadd,
            "XRANGE": self.stream_manger.xrange,
            "XREAD": self.stream_manger.xread,

            "MULTI": self.transaction_manager.multi,
            "EXEC": self.transaction_manager.exec
        }

    def execute(self, command, args):
        manager = self.commands.get(command)
        return manager(args)
    
