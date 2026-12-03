from src.commands.base import BaseCommandManager
from src.database.storage import DataType

class ListManager(BaseCommandManager):
    def _rappend_items(self, key, items) -> int:
        piece = self.db.get(key)
        condition = self.db.get_condition(key)
        with condition:
            for item in items:
                with self.db.lock:
                    piece.append(item)
                condition.notify_all()
            return len(piece)

    def _lappend_items(self, key, items) -> int:
        piece = self.db.get(key)
        condition = self.db.get_condition(key)
        with condition:
            for item in items:
                with self.db.lock:
                    piece.insert(0, item)
                condition.notify_all()
            return len(piece)

    def rpush(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            values = data[2:]
            self.db.set_list(key, None)
            length = self._rappend_items(key, values)
            return b":" + str(length).encode() + b"\r\n"

    def lpush(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            values = data[2:]
            self.db.set_list(key, None)
            length = self._lappend_items(key, values)
            return b":" + str(length).encode() + b"\r\n"

    def _lpop(self, key) -> bytes:
        with self.db.lock:
            if not self.db._is_exist(key):
                return b"$-1\r\n"

        data = self.db.get(key)
        if len(data) == 0:
            return b"$-1\r\n"

        with self.db.lock:
            value = data.pop(0)
        return self.utils.bulk_string(value)

    def _lpop_mul(self, key, count) -> bytes:
        with self.db.lock:
            if not self.db._is_exist(key):
                return b"*-1\r\n"

        data = self.db.get(key)
        if len(data) == 0:
            return b"*-1\r\n"
        
        if count < 0:
            return b"-ERR value is out of range\r\n"

        with self.db.lock:
            res = b"*" + str(min(count, len(data))).encode() + b"\r\n"
            for _ in range(min(count, len(data))):
                value = data.pop(0)
                res += self.utils.bulk_string(value)
        return res

    def lpop(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            if len(data) == 2:
                return self._lpop(key)
            else:
                count = int(data[2])
                return self._lpop_mul(key, count)

    def llen(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            with self.db.lock:
                if not self.db._is_exist(key):
                    return b":0\r\n"
            length = len(self.db.get(key))
            return b":" + str(length).encode() + b"\r\n"

    def _lrange(self, key, start, end) -> bytes:
        with self.db.lock:
            if not self.db._is_exist(key):
                return b"*0\r\n"

        data = self.db.get(key)
        if end < 0:
            end = len(data) + end + 1
        else:
            end += 1
        with self.db.lock:
            response = b"*" + str(len(data[start:end])).encode() + b"\r\n"
            for item in data[start:end]:
                response += self.utils.bulk_string(item)
        return response
        

    def lrange(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            start = int(data[2])
            end = int(data[3])
            return self._lrange(key, start, end)

    def _is_exist(self, key) -> bool:
        with self.db.lock:
            return self.db._is_exist(key)

    def _blpop(self, key, timeout) -> bytes:
        self.db.set_list(key, None)
        timeout = None if timeout == 0 else timeout
        condition = self.db.get_condition(key)
        if not condition:
            return b"-ERR invalid condition\r\n"

        with condition:
            state = condition.wait_for(
                    lambda: self._is_exist(key) and len(self.db.get(key)) > 0
                    ,timeout=timeout)
        if state is False:
            return b"*-1\r\n"

        data = self.db.get(key)
        if len(data) == 0:
            return b"*-1\r\n"

        value = self._lpop(key)
        return (
                b"*2\r\n"
                + self.utils.bulk_string(key)
                + value
                )


    def blpop(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            timeout = float(data[2])
            return self._blpop(key, timeout)

    def execute(self, command, args) -> bytes:
        handler = {
            "RPUSH": self.rpush,
            "LPUSH": self.lpush,
            "LPOP": self.lpop,
            "BLPOP": self.blpop,
            "LLEN": self.llen,
            "LRANGE": self.lrange,
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)

