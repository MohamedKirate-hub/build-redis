class SocketReader:
    def __init__(self, conn):
        self.conn = conn
        self.buffer = bytearray()

    def fill_buffer(self) -> None:
        data = self.conn.recv(1024)
        if not data:
            raise ConnectionError()
        self.buffer.extend(data)

    def read_line(self) -> bytes:
        while True:
            index = self.buffer.find(b"\r\n")
            if index != -1:
                result = self.buffer[:index]
                del self.buffer[:index+2]
                return result
            self.fill_buffer()

    def read_some(self, size=4096) -> bytes:
        if not self.buffer:
            self.fill_buffer()
        result = self.buffer[:size]
        del self.buffer[:size]
        return result

    def read_array(self, parser):
        while True:
            if self.buffer:
                result = parser.parse_array(bytes(self.buffer))
                
                if result is not None:
                    command, remain = result
                    self.buffer = bytearray(remain)
                    return command
            self.fill_buffer()
