import socket
import threading
import time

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

    def set_stream_value(self, data, id=None):
        value = {
                    id: {"fields": {}}
                }

        for item in data:
            key, val = item
            value[id]["fields"][key] = val
        return value

    def bulk_string(self, content: str):
        return (
                b"$"
                + str(len(content)).encode()
                + b"\r\n"
                + content.encode()
                + b"\r\n")

    def get_entities(self, database, key, latest_id):
        res = []
        if key not in database:
            return res

        res.append(key)
        items = database[key]["value"][::-1]

        if not items:
            return []

        id = self.convert_entry_id(latest_id)

        for item in items:
            item_id = list(item.keys())[0]
            if (item_id > id):
                res.append(
                        [
                            ["-".join(map(str, item_id)), [k, v]]
                            for k, v in item[item_id]["fields"].items()
                        ])
        return res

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

class RedisCommands:
    def __init__(self, conn, database: dict, client_data: dict):
        self.database = database
        self.conn = conn
        self.database_lock = threading.Lock()
        self.utils = RedisUtils(self.database)
        self.client_data = client_data
    
    def entry_id_generator(self, key, value: str):
        if value == "*":
            mils = int(time.time() * 1000)
            seq = 0
            if key in self.database:
                ids = [list(id.keys())[0] for id in self.database[key]["value"]]
                last_mils, last_seq = ids[0]
                if last_mils >= mils:
                    return last_mils, last_seq + 1
            return mils, seq

        mils, seq = value.split('-')
        if mils == "*":
            mils = int(time.time() * 1000)
        mils =int(mils)
        if seq == "*":
            seq = 0
            if key in self.database:
                ids = [list(id.keys())[0] for id in self.database[key]["value"]]
                last_mils, last_seq = ids[0]
                if mils == last_mils:
                    return mils, last_seq + 1
            if mils == 0 and seq == 0:
                seq = 1
        else:
            seq = int(seq)
        return mils, seq

    def entry_id_validator(self, key, value: tuple):
        if value == (0, 0):
            return "-ERR The ID specified in XADD must be greater than 0-0"
        if key in self.database and self.database[key]:
            new_mls, new_seq = value
            old_mls, old_seq = list(self.database[key]["value"][0].keys())[0]
            if old_mls > new_mls:
                return (
                    "-ERR The ID specified in XADD is equal or smaller "
                    "than the target stream top item"
                )

            elif old_mls == new_mls and old_seq >= new_seq:
                return (
                    "-ERR The ID specified in XADD is equal or smaller "
                    "than the target stream top item"
                    )
        return None

    def rpush(self, key, values):
        if key not in self.database:
            self.database[key] = []
        for item in values:
            value = self.utils.set_value(item)
            with self.database_lock:
                self.database[key].append(value)
        key_len = len(self.database[key])
        return (b":" + str(key_len).encode() + b"\r\n")
    
    def lpush(self, key, values):
        with self.database_lock:
            if key not in self.database:
                self.database[key] = []

        for value in values:
            value = self.utils.set_value(value)
            with self.database_lock:
                self.database[key].insert(0, value)

        key_len = len(self.database[key])
        return (b":" + str(key_len).encode() + b"\r\n")

    def lrange(self, key: str, start: int, end: int):
        if key not in self.database:
            return b"*0\r\n"
        if end < 0:
            end = len(self.database[key]) + end + 1
        else:
            end += 1
        response = b"*" + str(len(self.database[key][start:end])).encode() + b"\r\n"
        for item in self.database[key][start:end]:
            response += self.utils.bulk_string(str(item.get("value")))
        return response

    def llen(self, key):
        if key not in self.database:
            return b":0\r\n"
        return (b":" + str(len(self.database[key])).encode() + b"\r\n")
    
    def lpop(self, key):
        if key not in self.database or len(self.database[key]) == 0:
            return b"$-1\r\n"
        with self.database_lock:
            value = self.database[key].pop(0)
        return self.utils.bulk_string(value.get("value"))

    def lpop_mul(self, key, count: int):
        if key not in self.database or len(self.database[key]) == 0:
            return b"$-1\r\n"
        res = b"*" + str(count).encode() + b"\r\n"
        for _ in range(count):
            with self.database_lock:
                value = self.database[key].pop(0)
            res += self.utils.bulk_string(value.get("value"))
        return res

    def blpop(self, key, timout: int):
        value = b"*-1\r\n"
        res = b"*2\r\n"
        start_time = time.time() + timout
        while True:
            if timout == 0:
                if key not in self.database:
                    continue

                elif len(self.database[key]) == 0:
                    continue

                elif len(self.database[key]) > 0:
                    res += self.utils.bulk_string(key)
                    res += self.lpop(key)
                    return res
 
            elif key in self.database and len(self.database[key]) == 1:
                res += self.utils.bulk_string(key)
                res += self.lpop(key)
                return res

            elif time.time() >= start_time:
                break

        return value

    def key_type(self, key):
        if key not in self.database:
            return b"+none\r\n"
        if self.database[key]["type"]:
            data_type = self.database[key]["type"]
            return b"+" + data_type.encode() + b"\r\n"

    def retrieve(self, key):
        value = self.database.get(key, None)
        if value is None:
            return None
        if value.get('expire'):
            if time.time() >= value["expire_time"]:
                with self.database_lock:
                    del self.database[key]
                return None
        return value.get("value")

    def insert(self, data):
        if len(data) == 5:
            key = data[1]
            value = data[2]
            expire_flag = data[3].upper()
            expire_time = int(data[4])
            if expire_flag == "PX":
                expire_time /= 1000
            item = self.utils.set_value(value)
            item["expire"] = True
            item["expire_time"] = time.time() + expire_time
            with self.database_lock:
                self.database[key] = item

        elif len(data) == 3:
            key = data[1]
            value = data[2]
            item = self.utils.set_value(value)
            item["expire"] = False
            self.database[key] = item

        else:
            raise ValueError()

    def xadd(self, data):
        key = data[1]
        id = data[2]
        data = [(data[i], data[i+1]) for i in range(3, len(data), 2)]
        if "*" in id:
            id = self.entry_id_generator(key, id)
            value = self.utils.set_stream_value(data, id)
            with self.database_lock:
                if key not in self.database:
                    self.database[key] = {
                            "type": "stream",
                            "condition": threading.Condition(),
                            "value": []}
                
            with self.database[key]["condition"]:
                self.database[key]["value"].insert(0, value)
                self.database[key]["condition"].notify_all()

            return self.utils.bulk_string('-'.join(map(str, id)))

        else:
            id = self.utils.convert_entry_id(id)
            message = self.entry_id_validator(key, id)
            value = self.utils.set_stream_value(data, id)
            if message is None:
                with self.database_lock:
                    if key not in self.database:
                        self.database[key] = {
                                "type": "stream",
                                "condition": threading.Condition(),
                                "value": []}

                with self.database[key]["condition"]:
                    self.database[key]["value"].insert(0, value)
                    self.database[key]["condition"].notify_all()

                return self.utils.bulk_string('-'.join(map(str, id)))
            else:
                return str(message).encode() + b"\r\n"

    def xrange(self, data):
        if len(data) != 4:
            pass
        key = data[1]
        ids = [
            id
            for item in self.database[key]["value"]
            for id in item]

        if self.utils.is_digit(data[2]):
            start_mils, start_seq = int(data[2]), 0
        elif data[2] == '-':
            start_mils, start_seq = min(ids)
        else:
            start_mils, start_seq = list(map(int, data[2].split('-')))

        if self.utils.is_digit(data[3]):
                end_mils, end_seq = int(data[3]), 0
        elif data[3] == '+':
            end_mils, end_seq = max(ids)
        else:
            end_mils, end_seq = list(map(int, data[3].split('-')))

        
        if key not in self.database:
            pass

        res = []
        for item in self.database[key]["value"][::-1]:
            id = list(item.keys())[0]
            if id[0] in range(start_mils, end_mils+1) and id[1] in range(start_seq, end_seq+1):
                res.extend([
                    ["-".join(list(map(str, k))), [v_key, v_val]]
                    for k,  v in item.items()
                    for v_key, v_val in v["fields"].items()
                ])
        value = self.utils.xrange_bulk_string(res)
        return value

    def xread(self, data):
        blocked = False

        if "block" in data:
            blocked = True
            timeout = int(data[2])
            t_timeout = time.time() + timeout / 1000

        type_index = data.index("streams")
        parts = data[type_index+1:]
        mid = len(parts) // 2
        ids = parts[mid:]
        keys = parts[:mid]

        data = []
        while blocked:
            available = False
            
            if "$" in ids:
                latest_id = {}
                for stream_key in keys:
                    res = [stream_key]
                    with self.database_lock:
                        if stream_key not in self.database:
                            self.database[stream_key] = {
                                    "type": "stream",
                                    "condition": threading.Condition(),
                                    "value": []}

                        if self.database[stream_key].get("value"):
                            latest_id[stream_key] = next(
                                    iter(self.database[stream_key]["value"][0])
                                    )
                        else:
                            latest_id[stream_key] = (0, 0)

                with self.database[stream_key]["condition"]:
                    wait_timeout = None if timeout == 0 else timeout / 1000
                    self.database[stream_key]["condition"].wait(timeout=wait_timeout)

                if len(latest_id) == 0:
                    return b"*-1\r\n"
                for stream_key in keys:
                    res = [stream_key]
                    for entry in self.database[stream_key]["value"]:
                        key_id, value = next(iter(entry.items()))
                        if key_id > latest_id[stream_key]:
                            res.append([
                                    ["-".join(map(str, key_id)), [k, v]]
                                    for k, v in value['fields'].items()
                                     ])
                    if len(res) > 1:
                        data.append(res)
                if len(data) == 0:
                    return b"*-1\r\n"
                return self.utils.xread_encoder(data)

            elif timeout == 0:
                for key, id in zip(keys, ids):
                    entities = self.utils.get_entities(self.database, key, id)

                    if len(entities) > 1:
                        available = True
                        break

                if available:
                    break
            else:
                if time.time() >= t_timeout:
                    return b"*-1\r\n"

                for key, id in zip(keys, ids):
                    entities = self.utils.get_entities(self.database, key, id)

                    if len(entities) > 1:
                        available = True
                        break

                if available:
                    break
            time.sleep(0.01)

        for key, id in zip(keys, ids):
            res = self.utils.get_entities(self.database, key, id)
            if len(res) > 1:
                data.append(res)

        return self.utils.xread_encoder(data)

    def incr(self, data):
        key = data[1]
        with self.database_lock:
            if key not in self.database:
                self.database[key] = {
                    "type": "string",
                    "value": "0"
                }
            value = self.database[key]["value"]
            try:
                new_value = str(int(value) + 1)
                self.database[key]["value"] = new_value
            except ValueError:
                return b"-ERR value is not an integer or out of range\r\n"
        return b":" + new_value.encode() + b"\r\n"

    def exec(self):
        if not self.client_data["in_multi"]:
            return b"-ERR EXEC without MULTI\r\n"

class RedisExecution:
    def __init__(self, conn, database,
                 client_data):
        self.conn = conn
        self.database = database
        self.client_data = client_data
        self.commands = RedisCommands(conn=conn, database=database,
                                      client_data=client_data)
        self.utils = self.commands.utils

    def exec_command(self, data: list):
        if data[0] == "ECHO":
            self.conn.sendall(self.utils.bulk_string(data[1]))

        elif data[0] == "SET":
            self.commands.insert(data)
            self.conn.sendall(b"+OK\r\n")

        elif data[0] == "INCR":
            value = self.commands.incr(data)
            self.conn.sendall(value)

        elif data[0] == "GET":
            key = data[1]
            value = self.commands.retrieve(key)
            if value is None:
                self.conn.sendall(b"$-1\r\n")
            else:
                self.conn.sendall(self.utils.bulk_string(value))

        elif data[0] == "RPUSH":
            value = self.commands.rpush(data[1], data[2:])
            self.conn.sendall(value)
        
        elif data[0] == "LPUSH":
            value = self.commands.lpush(data[1], data[2:])
            self.conn.sendall(value)

        elif data[0] == "LRANGE":
            if len(data) != 4:
                raise ValueError()
            if (not self.utils.is_digit(data[2])
                or not self.utils.is_digit(data[3])):
                raise ValueError("here")

            value = self.commands.lrange(data[1],
                                int(data[2]),
                                int(data[3]))
            self.conn.sendall(value)

        elif data[0] == "LLEN":
            value = self.commands.llen(data[1])
            self.conn.sendall(value)

        elif data[0] == "LPOP":
            if len(data) == 3:
                value = self.commands.lpop_mul(data[1], int(data[2]))
            else:
                value = self.commands.lpop(data[1])
            self.conn.sendall(value)

        elif data[0] == "BLPOP":
            value = self.commands.blpop(data[1], float(data[2]))
            self.conn.sendall(value)

        elif data[0] == "TYPE":
            value = self.commands.key_type(data[1])
            self.conn.sendall(value)

        elif data[0] == "XADD":
            value = self.commands.xadd(data)
            self.conn.sendall(value)

        elif data[0] == "XRANGE":
            value = self.commands.xrange(data)
            self.conn.sendall(value)

        elif data[0] == "XREAD":
            value = self.commands.xread(data)
            self.conn.sendall(value)
        
        elif data[0] == "MULTI":
            self.conn.sendall(b"+OK\r\n")

        elif data[0] == "EXEC":
            value = self.commands.exec()
            self.conn.sendall(value)

        elif data[0] == "PING":
            self.conn.sendall(b"+PONG\r\n")

class ServerManager:
    def __init__(self):
        ...

class ListManager:
    ...

class TransactionManager:
    def __init__(self):
        ...

class Server:
    def __init__(self, host, port):
        self.port = port
        self.host = host
        self.redis_parser = RedisParser()
        self.database = {}
        self.clients_lock = threading.Lock()
        self.clients = {}

    def _response(self, conn, client_address):
        with self.clients_lock:
            client_data = self.clients[client_address]
        redis_exec = RedisExecution(conn, self.database,
                                    client_data)
        while True:
            data = conn.recv(1024)
            if not data:
                break
            args = self.redis_parser.parse_array(data)
            redis_exec.exec_command(args)

        conn.close()

    def start_server(self):
        with socket.create_server((self.host, self.port),
                                  reuse_port=True) as server:
            while True:
                conn, address = server.accept()
                with self.clients_lock:
                    if address not in self.clients:
                        self.clients[address] = {
                                "in_multi": False,
                                "queue": []
                                }
                threading.Thread(target=self._response, args=(conn, address)).start()


def main():
    server = Server("localhost", 6379)
    server.start_server()

if __name__ == "__main__":
    main()
