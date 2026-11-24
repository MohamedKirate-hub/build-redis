import socket
import threading
import time

class RedisCommands:
    def __init__(self, database: dict):
        self.database = database

class RedisParser:
    def __init__(self):
        ...

    def bulk_string(self, content: str):
        return (
                b"$"
                + str(len(content)).encode()
                + b"\r\n"
                + content.encode()
                + b"\r\n"
                )

    def _read_line(data: bytes, pos: int):
        end = data.index("\r\n", pos)
        return int(data[pos:end]), end + 2

    def _parse_bulk_string(data: bytes, pos: int):
        if data[pos:pos+1] != b"$":
            raise ValueError("Expected bulk string")

        content_len, pos = self._read_line(data, pos + 1)
        if content_len == -1:
            return None, pos
        if content_len < -1:
            raise ValueError("Invalid bulk string length")
        
        end = pos + content_len

        if data[end: end+2] != b'\r\n':
            raise ValueError("Missing CRLF after bulk string")

       return data[pos:end].decode(), end + 2

   def _parse_array(data: bytes):
        if data[:1] != b"*":
            raise ValueError("Expected array")

        count, pos = self._read_line(data, 1)
        result = []
        for _ in range(count):
            content, pos = self._parse_bulk_string(data, pos)
            result.append(content)
        return result

class Server:
    def __init__(self, host, port):
        self.port = port
        self.host = host
        self.redis = self.Redis()
    
    def _response(self, conn):
        while True:
            data = conn.recv(1024)
            if not data:
                break
            conn.sendall(b"+PONG\r\n")
        conn.close()

    def start_server(self):
        with socket.create_server((self.host, self.port),
                                  reuse_port=True) as server:
            while True:
                conn, _ = server.accept()
                threading.Thread(target=self._response, args=(conn,)).start()

