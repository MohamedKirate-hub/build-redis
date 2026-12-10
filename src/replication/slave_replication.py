from src.parser.parser import CommandParser
from src.commands.manager import CommandManager
from src.server.socket import SocketReader
import socket

class SlaveReplicationManager:
    def __init__(self, db, clients_db, metadata, replport):
        self.db = db
        self.clients_db = clients_db
        self.metadata = metadata

        self.master_host = self.metadata.master_host
        self.master_port = self.metadata.master_port
        self.replport = replport
        self.parser = CommandParser()
        self.offset = 0

    def connect_to_master(self):
        conn = socket.create_connection((self.master_host,
                                         self.master_port))
        return conn

    def send_commands(self, conn, *args):
        request = [f"*{len(args)}\r\n".encode()]
        for cmd in args:
            value = str(cmd).encode()
            request.append(
                (f"${len(value)}\r\n".encode()
                + value
                + b"\r\n"
                )
            )
        conn.sendall(b"".join(request))
    
    def manager(self, conn, command, args) -> bool:
        handler = {
                "REPLCONF": self.replconf
                }

        executer = handler.get(command)
        if executer:
            executer(conn, args)
            return True
        return False

    def send_ping(self, conn, reader):
        self.send_commands(conn, "PING")
        response = reader.read_line()
        if response != b"+PONG":
            raise ConnectionError("Connetion To Master is Failed")
        return response

    def send_replconf(self, conn, reader):
        self.send_commands(conn, "REPLCONF", "listening-port", str(self.replport))
        response = reader.read_line()
        if response != b"+OK":
            raise ConnectionError()

        self.send_commands(conn, "REPLCONF", "capa", "psync2")
        response = reader.read_line()
        if response != b"+OK":
            raise ConnectionError()

    def replconf(self, conn, args):
        if args[0].upper() == "GETACK":
            self.send_commands(conn, "REPLCONF", "ACK", str(self.offset))

    def send_psync(self, conn) -> None:
        self.send_commands(conn, "PSYNC", "?", "-1")

    def read_rdb(self, conn, reader) -> None:
        header = reader.read_line()
        if not header.startswith(b"$"):
            raise ConnectionError()

        rdb_size = int(header[1:])
        rdb_data = reader.read_some(rdb_size)

    def listen_to_master(self, conn, command_manager):
        buffer = bytearray()
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            buffer.extend(chunk)

            while buffer:
                result = self.parser.parse_array(bytes(buffer))
                if result is None:
                    break

                command, remain = result
                consumed = len(buffer) - len(remain)
                self.offset += consumed
                buffer = bytearray(remain)
                if self.manager(conn, command[0], command[1:]):
                    continue
                command_manager.execute(command[0], command[1:])

    def start_replication(self):
        conn = self.connect_to_master()
        reader = SocketReader(conn)

        self.send_ping(conn, reader)
        self.send_replconf(conn, reader)
        self.send_psync(conn)

        response = reader.read_line()
        if response.startswith(b"+FULLRESYNC"):
            self.read_rdb(conn, reader)

        command_manager = CommandManager(conn, (0, 0),
                                         self.db, self.clients_db,
                                         self.metadata)
        self.listen_to_master(conn, command_manager)


