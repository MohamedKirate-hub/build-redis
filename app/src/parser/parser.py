class RedisParser:
    def __init__(self):
        ...

    def _read_line(self, data: bytes, pos: int):
        end = data.index(b"\r\n", pos)
        return int(data[pos:end]), end + 2

    def parse_bulk_string(self, data: bytes, pos: int):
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

    def parse_array(self, data: bytes):
        if data[:1] != b"*":
            raise ValueError("Expected array")

        count, pos = self._read_line(data, 1)
        result = []
        for _ in range(count):
            content, pos = self.parse_bulk_string(data, pos)
            result.append(content)
        return result