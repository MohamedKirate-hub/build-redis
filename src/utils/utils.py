class RedisUtils:
    def __init__(self, database: dict):
        self.database = database

    def is_digit(self, s: bytes):
        try:
            int(s)
            return True
        except ValueError:
            return False

    def xread_encoder(self, data) -> bytes:
        response = b"*" + str(len(data)).encode() + b"\r\n"
        for item in data:
            response += (b"*" + str(len(item)).encode() + b"\r\n")
            response += self.bulk_string(item[0])
            response += self.xrange_bulk_string(item[1])
        return response

    def set_value(self, value):
        if isinstance(value, str | int):
            v_type = "string"
        else:
            v_type = "test"
        return {
                "type": v_type,
                "value": value
                }

    def bulk_string(self, content: str):
        return (
                b"$"
                + str(len(content)).encode()
                + b"\r\n"
                + content.encode()
                + b"\r\n")

    def convert_entry_id(self, value):
        if '-' not in value:
            raise ValueError()

        try:
            mils, seq = value.split('-')
            mils_num, seq_num = int(mils), int(seq)
            return (mils_num, seq_num)
        except ValueError:
            raise ValueError()

    def xrange_bulk_string(self, data: list):
        response = b"*" + str(len(data)).encode() + b"\r\n"
        for item in data:
            response += b"*2\r\n"
            response += self.bulk_string(item[0])
            response += (b"*" + str(len(item[1])).encode() + b"\r\n")

            for val in item[1]:
                response += self.bulk_string(val)
        return response
    
    def encode_command(self, command) -> bytes:
        response = f"*{len(command)}\r\n".encode()
        for key in command:
            response += self.bulk_string(key)
        return response

