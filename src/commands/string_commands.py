from src.commands.base import BaseCommandManager

class StringManager(BaseCommandManager):
    def _set(self, data) -> bytes:
        self.clients_db.set(self.address)
        client_data = self.clients_db.get(self.address)
        if client_data["active"]:
            self.clients_db.add(self.address, data)
            return b"+QUEUED\r\n"
        else:
            key = data[1]
            value = data[2]
            self.db.set(key, value)
            return b"+OK\r\n"

    def _set_expire(self, data):
        self.clients_db.set(self.address)
        client_data = self.clients_db.get(self.address)
        if client_data["active"]:
            self.clients_db.add(self.address, data)
            return b"+QUEUED\r\n"
        else:
            key = data[1]
            value = data[2]
            expire_flag = data[3].upper()
            expire_time = int(data[4])
            if expire_flag == "PX":
                expire_time /= 1000
            self.db.set_expire(key, value, expire_time)
            return b"+OK\r\n"

    def get(self, data):
        self.clients_db.set(self.address)
        client_data = self.clients_db.get(self.address)
        if client_data["active"]:
            self.clients_db.add(self.address, data)
            return b"+QUEUED\r\n"
        else:
            key = data[1]
            value = self.db.get(key)
            return self.utils.bulk_string(value)


    def incr(self, data):
        self.clients_db.set(self.address)
        client_data = self.clients_db.get(self.address)
        if client_data["active"]:
            self.clients_db.add(self.address, data)
            return b"+QUEUED\r\n"
        else:
            key = data[0]
            if not self.db._exist(key):
                self.db.set(key, "0")
            value = self.db.get(key)
            try:
                value = str(int(value) + 1)
                self.db.set(key, value)
                return b":" + value.encode() + b"\r\n"
            except ValueError:
                return b"-ERR value is not an integer or out of range\r\n"

