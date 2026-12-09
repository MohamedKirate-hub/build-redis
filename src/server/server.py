from src.parser.parser import CommandParser
from src.commands.manager import CommandManager
from src.database.storage import DataBaseManager
from src.database.clients import ClientsStorage
from src.database.server import ServerMetaData
from src.replication.slave_replication import SlaveReplicationManager
from src.replication.master_replication import MasterReplicationManager
import threading
import socket

class Server:
    def __init__(self, host, port, master_address):
        self.host = host
        self.port = port
        self.metadata = ServerMetaData(master_address)
        self.parser = CommandParser()
        self.db = DataBaseManager()
        self.clients_db = ClientsStorage()

        if self.metadata.is_master:
            self.repl_manager = MasterReplicationManager(self.db,
                                                         self.clients_db,
                                                         self.metadata)
        else:
            self.repl_manager = SlaveReplicationManager(
                                                    self.db,
                                                    self.clients_db,
                                                    self.metadata,
                                                    self.port)
    
    def is_write_cmd(self, cmd) -> bool:
        commands = ("SET", "INCR", "RPUSH", "LPUSH", "LPOP",
                    "BLPOP", "XADD")
        if cmd in commands:
            return True
        return False

    def _response_sender(self, manager, conn, data, address) -> None:
        command = data[0]
        args = data[1:]
        response = manager.execute(command, args)

        if self.metadata.is_master and self.is_write_cmd(command):
            self.repl_manager.propagate(conn, address, data)

        if response is None:
            response = self.repl_manager.manager(conn, address, data)
        
        if len(response) == 2:
            conn.sendall(response[0])
            conn.sendall(response[1])
        else:
            conn.sendall(response)

    def _response(self, conn, address , command_manger):
        buffer = b""
        while True:
            chunk = conn.recv(1024)
            if not chunk:
                break
            buffer += chunk
            while buffer:
                result = self.parser.parse_array(buffer)
                if result is None:
                    break
                command, buffer = result
                self._response_sender(command_manger, conn, command, address)
        conn.close()

    def start_server(self):
        with socket.create_server((self.host, self.port),
                                  reuse_port=True) as server:
            if not self.metadata.is_master:
                threading.Thread(target = self.repl_manager.start_replication).start()

            while True:
                conn, address = server.accept()
                command_manger = CommandManager(conn, address,
                                                self.db, self.clients_db,
                                                self.metadata)
                threading.Thread(target=self._response, args=(conn, address, command_manger)).start()
