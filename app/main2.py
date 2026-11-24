import socket
import threading
import time

class RedisCommands:
    def __init__(self, conn, database: dict):
        self.database = database
        self.conn = conn

    def bulk_string(self, content: str):
        return (
                b"$"
                + str(len(content)).encode()
                + b"\r\n"
                + content.encode()
                + b"\r\n")

    def get_database(self):
        return self.database
    
    def retrieve(self, key):
        value = self.database.get(key, None)
        if value is None:
            return None
        return value.get("value")

    def insert(self, data):
        if len(data) == 5:
            key = data[0]
            value = data[1]
            expire_flag = data[2].upper()
            expire_time = int(data[3])
            if expire_flag == "PX":
                expire_time /= 1000
            self.database[key] = {
                    "value": value,
                    "expire": True,
                    "expire_time": time.time() + expire_time
                    }

        elif len(data) == 3:
            key = data[0]
            value = data[1]
            self.database[key] = {
                    "value": value,
                    "expire": False
                    }

        else:
            raise ValueError()

    def exec_command(self, data: list):
        if data[0] == "ECHO":
            self.conn.sendall(self.bulk_string(data[1]))

        elif data[0] == "SET":
            self.insert(data)
            self.conn.sendall(b"+OK")

        elif data[0] == "GET":
            key = data[1]
            value = self.retrieve(key)
            if value is None:
                self.conn.sendall(b"$-1\r\n")
            else:
                self.conn.sendall(self.bulk_string(value))
        
        elif data[0] == "PING":
            self.conn.sendall(b"+PONG\r\n")

class RedisParser:
    def __init__(self):
        ...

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

