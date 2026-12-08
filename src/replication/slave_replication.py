from src.parser.parser import CommandParser
import socket

class SlaveReplicationManager:
    def __init__(self, replport, master_host, master_port):
        self.master_host = master_host
        self.master_port = master_port
        self.replport = replport
        self.parser = CommandParser()
        self.conn = None

    def connect_to_master(self):
        self.conn = socket.create_connection((self.master_host, self.master_port))

    def send_commands(self, *args):
        request = [f"*{len(args)}\r\n".encode()]
        for cmd in args:
            value = str(cmd).encode()
            request.append(
                (f"${len(value)}\r\n".encode()
                + value
                + b"\r\n"
                )
            )
        self.conn.sendall(b"".join(request))

    def read_line(self) -> bytes:
        data = bytearray()
        while not data.endswith(b"\r\n"):
            chunk = self.conn.recv(1024)
            if not chunk:
                break
            data.extend(chunk)
        return bytes(data[:-2])

    def send_ping(self):
        self.send_commands("PING")
        response = self.read_line()
        if response != b"+PONG":
            raise ConnectionError("Connetion To Master is Failed")
        return response


    def send_replconf(self):
        self.send_commands("REPLCONF", "listening-port", str(self.replport))
        response = self.read_line()
        if response != b"+OK":
            raise ConnectionError()

        self.send_commands("REPLCONF", "capa", "psync2")
        response = self.read_line()
        if response != b"+OK":
            raise ConnectionError()

    def send_psync(self) -> None:
        self.send_commands("PSYNC", "?", "-1")
        response = self.read_line()

    def listen_to_master(self, command_manager):
        buffer = bytearray()
        while True:
            chunk = self.conn.recv(1024)
            if not chunk:
                break
            buffer.extend(chunk)

            while buffer:
                result = self.parser.parse_array(bytes(buffer))
                if result is None:
                    break
                command, remain = result
                buffer = bytearray(remain)
                command_manager.execute(command[0], command)
            
            

    def handshake(self):
        self.connect_to_master()
        self.send_ping()
        self.send_replconf()
        self.send_psync()
