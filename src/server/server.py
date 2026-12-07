from src.parser.parser import CommandParser
from src.commands.manager import CommandManager
from src.database.storage import DataBaseManager
from src.database.clients import ClientsStorage
from src.database.server import ServerMetaData
from src.replication.slave_replication import ReplicationManager
import threading
import socket

class Server:
    def __init__(self, host, port, master_address):
        self.host = host
        self.port = port
        self.metadata = ServerMetaData(master_address)
        self.parser = CommandParser()
        self.db = DataBaseManager()
        self.repl_manager = ReplicationManager(self.port, self.metadata.master_host,
                                               self.metadata.master_port)
        self.clients_db = ClientsStorage()

    def _response_sender(self, manager, conn, data) -> None:
        command = data[0]
        args = data[1:]

        response = manager.execute(command, args)
        conn.sendall(response)

    def _response(self, conn, address):
        command_manger = CommandManager(conn, address,
                                             self.db,
                                             self.clients_db,
                                             self.metadata)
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
                self._response_sender(command_manger, conn, command)
        conn.close()

    def start_server(self):
        with socket.create_server((self.host, self.port),
                                  reuse_port=True) as server:
            if not self.metadata.is_master:
                self.repl_manager.handshake()
            while True:
                conn, address = server.accept()
                threading.Thread(target=self._response, args=(conn, address)).start()
