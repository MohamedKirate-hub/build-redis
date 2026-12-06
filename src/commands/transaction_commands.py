from src.commands.base import BaseCommandManager
from src.commands.key_manager import KeyManager
from src.commands.server_commands import ServerManger
from src.commands.string_commands import StringManager
from src.commands.list_commands import ListManager
from src.commands.stream_commands import StreamManager
import time

class TransactionManager(BaseCommandManager):
    def _manager_setup(self):
        self.string_manger = StringManager(self.conn, self.address,
                                           self.db, self.clients_db,
                                           self.metadata)
        self.key_manger = KeyManager(self.conn, self.address,
                                     self.db, self.clients_db,
                                     self.metadata)
        self.server_manager = ServerManger(self.conn, self.address,
                                           self.db, self.clients_db,
                                           self.metadata)
        self.list_manager = ListManager(self.conn, self.address,
                                        self.db, self.clients_db,
                                        self.metadata)
        self.stream_manger = StreamManager(self.conn, self.address,
                                           self.db, self.clients_db,
                                           self.metadata)

        self.commands = {
            "INCR": self.string_manger,
            "GET": self.string_manger,
            "SET": self.string_manger,

            "TYPE": self.key_manger,

            "ECHO": self.server_manager,
            "PING": self.server_manager,

            "RPUSH": self.list_manager,
            "LPUSH": self.list_manager,
            "LPOP": self.list_manager,
            "LLEN": self.list_manager,
            "LRANGE": self.list_manager,
            "BLPOP": self.list_manager,

            "XADD": self.stream_manger,
            "XRANGE": self.stream_manger,
            "XREAD": self.stream_manger,

            "DISCARD": self,
            # "WATCH": self,
        }
        self.watched_commands = ["SET", "INCR", "RPUSH", "LPUSH", "LPOP", "BLPOP", "XADD"], 
    
    def discard(self, data) -> bytes:
        if not self.clients_db._is_active(self.address):
            return b"-ERR DISCARD without MULTI\r\n"
        self.clients_db.discard(self.address)
        return b"+OK\r\n"

    def multi(self, data) -> bytes:
        if not self.clients_db._is_active(self.address):
            self.clients_db.activate(self.address)
        return b"+OK\r\n"

    def exec(self, data) -> bytes:
        if not self.clients_db.is_active(self.address):
            return b"-ERR EXEC without MULTI\r\n"

        self.clients_db.deactivate(self.address)
        self._manager_setup()
        watched = self.clients_db.get(self.address)["watched"]

        for key, version in watched.items():
            current_version = self.db.versions.get(key, 0)
            if current_version != version:
                self.clients_db.discard(self.address)
                return b"*-1\r\n"

        commands = self.clients_db.get_queue(self.address)
        results = []
        for command in commands:
            cmd = command[0].upper()
            args = command[1:]
            manager = self.commands.get(cmd)
            response = manager.execute(cmd, args)
            results.append(response)

        return (
                f"*{len(results)}\r\n".encode()
                + b"".join(results)
                )

    def watch(self, data) -> bytes:
        if self.clients_db.is_active(self.address):
            return b"-ERR WATCH inside MULTI is not allowed\r\n"
        
        client = self.clients_db.get(self.address)
        with self.db.lock:
            for key in data[1:]:
                version = self.db.versions.get(key, 0)
                self.clients_db.tracking(self.address, key, version)
        return b"+OK\r\n"
    
    def unwatch(self, data) -> bytes:
        self.clients_db.clear_tracker(self.address)
        return b"+OK\r\n"

    def execute(self, command, args) -> bytes:
        handler = {
            "MULTI": self.multi,
            "EXEC": self.exec,
            "DISCARD": self.discard,
            "WATCH": self.watch,
            "UNWATCH": self.unwatch
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)

