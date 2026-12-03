from src.commands.base import BaseCommandManager
import time
import threading
from src.database.storage import DataType

class StreamManager(BaseCommandManager):

    def get_entities(self, key, latest_id):
        res = []
        with self.db.lock:
            if key not in self.db.database:
                return res

        res.append(key)
        items = self.db.get(key)[::-1]

        if not items:
            return []

        id = self.utils.convert_entry_id(latest_id)
        
        with self.db.lock:
            for item in items:
                item_id = list(item.keys())[0]
                if (item_id > id):
                    res.append(
                            [
                                ["-".join(map(str, item_id)), [k, v]]
                                for k, v in item[item_id]["fields"].items()
                            ])
            return res

    def entry_id_generator(self, key, value: str):
        if value == "*":
            with self.db.lock:
                mils = int(time.time() * 1000)
                seq = 0
                if self.db._is_exist(key):
                    ids = [list(id.keys())[0] for id in self.db.database[key]["value"]]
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
            with self.db.lock:
                if self.db._is_exist(key):
                    ids = [list(id.keys())[0] for id in self.db.database[key]["value"]]
                    last_mils, last_seq = ids[0]
                    if mils == last_mils:
                        return mils, last_seq + 1
                if mils == 0 and seq == 0:
                    seq = 1
        else:
            seq = int(seq)
        return mils, seq

    def _entry_id_validator(self, key, value: tuple):
        if value == (0, 0):
            return "-ERR The ID specified in XADD must be greater than 0-0"
        with self.db.lock:
            if self.db._is_exist(key):
                data = self.db.database[key]["value"]
                new_mls, new_seq = value
                old_mls, old_seq = list(data[0].keys())[0]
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

    def _xadd(self, key, id, data):
        data = [(data[i], data[i+1]) for i in range(3, len(data), 2)]
        if "*" in id:
            id = self.entry_id_generator(key, id)
            value = self.db.set_stream_value(id, data)

            with self.db.lock:
                if key not in self.db.database:
                    self.db.database[key] = {
                            "type": DataType.STREAM,
                            "condition": threading.Condition(),
                            "value": []}

            condition = self.db.get_condition(key)
            with condition:
                with self.db.lock:
                    self.db.database[key]["value"].insert(0, value)
                condition.notify_all()

            return self.utils.bulk_string('-'.join(map(str, id)))

        else:
            id = self.utils.convert_entry_id(id)
            message = self._entry_id_validator(key, id)
            value = self.db.set_stream_value(id, data)
            if message is None:
                with self.db.lock:
                    if key not in self.db.database:
                        self.db.database[key] = {
                                "type": DataType.STREAM,
                                "condition": threading.Condition(),
                                "value": []}

                condition = self.db.get_condition(key)
                with condition:
                    with self.db.lock:
                        self.db.database[key]["value"].insert(0, value)
                    condition.notify_all()

                return self.utils.bulk_string('-'.join(map(str, id)))
            else:
                return str(message).encode() + b"\r\n"

    def _xrange(self, data) -> bytes:
        with self.db.lock:
            key = data[1]
            ids = [
                id
                for item in self.db.database[key]["value"]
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

            res = []
            for item in self.db.database[key]["value"][::-1]:
                id = list(item.keys())[-1]
                if (start_mils, start_seq) <= id <= (end_mils, end_seq):
                    res.extend([
                        ["-".join(list(map(str, k))), [v_key, v_val]]
                        for k,  v in item.items()
                        for v_key, v_val in v["fields"].items()
                    ])
            value = self.utils.xrange_bulk_string(res)
            return value

    def _xread(self, data):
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
                    with self.db.lock:
                        if stream_key not in self.db.database:
                            self.db.database[key] = {
                                    "type": DataType.STREAM,
                                    "condition": threading.Condition(),
                                    "value": []}

                    condition = self.db.get_condition(stream_key)
                    with condition:
                        with self.db.lock:
                            if self.db.database[stream_key].get("value"):
                                latest_id[stream_key] = next(
                                        iter(self.db.database[stream_key]["value"][0])
                                        )
                            else:
                                latest_id[stream_key] = (0, 0)

                        wait_timeout = None if timeout == 0 else timeout / 1000
                        condition.wait(timeout=wait_timeout)

                if len(latest_id) == 0:
                    return b"*-1\r\n"

                with self.db.lock:
                    for stream_key in keys:
                        res = [stream_key]
                        for entry in self.db.database[stream_key]["value"]:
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
                    entities = self.get_entities(key, id)

                    if len(entities) > 1:
                        available = True
                        break

                if available:
                    break
            else:
                if time.time() >= t_timeout:
                    return b"*-1\r\n"

                for key, id in zip(keys, ids):
                    entities = self.get_entities(key, id)

                    if len(entities) > 1:
                        available = True
                        break

                if available:
                    break
            time.sleep(0.01)

        for key, id in zip(keys, ids):
            res = self.get_entities(key, id)
            if len(res) > 1:
                data.append(res)
        return self.utils.xread_encoder(data)

    def xadd(self, data) -> bytes:
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            key = data[1]
            id = data[2]
            return self._xadd(key, id, data)

    def xrange(self, data):
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            return self._xrange(data)

    def xread(self, data):
        if self.is_in_transaction():
            return self.queue_command(data)
        else:
            return self._xread(data)

    def execute(self, command, args) -> bytes:
        handler = {
            "XREAD": self.xread,
            "XADD": self.xadd,
            "XRANGE": self.xrange,
        }
        manager = handler.get(command.upper())
        data = [command.upper(), *args]
        return manager(data)

