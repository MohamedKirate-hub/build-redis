from src.commands.base import BaseCommandManager

class StringManager(BaseCommandManager):
    def _set(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            value = data[2]
            self.db.set(key, value)
            return b"+OK\r\n"

    def _set_expire(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            value = data[2]
            expire_flag = data[3].upper()
            expire_time = int(data[4])
            if expire_flag == "PX":
                expire_time /= 1000
            self.db.set_expire(key, value, expire_time)
            return b"+OK\r\n"

    def set(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        if len(data) == 5:
            return self._set_expire(data)
        else:
            return self._set(data)

    def get(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            self.db._is_expire(key)
            value = self.db.get(key)
            if value is None:
                return b"$-1\r\n"
            return self.utils.bulk_string(value)


    def incr(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            if not self.db._is_exist(key):
                value = self.db.set(key, "0")
            value = self.db.get(key)
            try:
                value = str(int(value) + 1)
                self.db.set(key, value)
                return b":" + value.encode() + b"\r\n"
            except ValueError:
                return b"-ERR value is not an integer or out of range\r\n"

    def execute(self, command, args) -> bytes:
        handler = {
            "GET": self.get,
            "SET": self.set,
            "INCR": self.incr
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)
