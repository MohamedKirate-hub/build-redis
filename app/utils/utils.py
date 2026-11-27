class RedisUtils:
    def __init__(self, database: dict):
        self.database = database

    def is_digit(self, s: bytes):
        try:
            int(s)
            return True
        except ValueError:
            return False

    def set_value(self, value):
        if isinstance(value, str | int):
            v_type = "string"
        else:
            v_type = "test"
        return {
                "type": v_type,
                "value": value
                }

    def set_stream_value(self, data, id=None):
        value = {
            "type": "stream",
            "id": id,
            "fields": {}
        }
        for item in data:
            key, val = item
            value["fields"][key] = val
        return value

    def bulk_string(self, content: str):
        return (
                b"$"
                + str(len(content)).encode()
                + b"\r\n"
                + content.encode()
                + b"\r\n")