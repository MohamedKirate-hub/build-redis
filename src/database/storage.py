from enum import Enum
import threading
import json
import time

class DataTypes(Enum):
    NONE = "none"
    STRING = "string"
    STREAM = "stream"
    LIST = "list"

class DataBaseManager:
    def __init__(self) -> None:
        self.database = {}
        self.lock = threading.Lock()

    def _is_exist(self, key) -> bool:
        self._is_expire(key)
        return key in self.database

    def is_exist(self, key) -> bool:
        with self.lock:
            self._is_expire(key)
            return key in self.database

    def _is_expire(self, key) -> None:
        with self.database_lock:
            if (self._is_exist(key)
                and self.database[key]['expire']):
                if time.time() >= self.database[key]['time']:
                    self.delete(key)


    def set(self, key, value) -> bool:
        with self.lock:
            if not self._is_exist(key):
                self.database[key] = {
                    "type": DataTypes.STRING,
                    "expire": False,
                    "value": value
                }
            self.database[key]['value'] = value

    def set_list(self, key, value):
        with self.db.lock:
            if not self._exist(key):
                self.database[key] = {
                    "type": DataType.LIST,
                    "condition": threading.Condition(),
                    "value": []
                }
            if value is not None:
                self.database[key]['value'] = value
    
    def set_stream(self, key, value=None) -> None:
        with self.lock:
            if not self._exist(key)
                self.database[key] = {
                        "type": DataTypes.STREAM,
                        "condition": threading.Condition(),
                        "value": []
                        }
            if value is not None:
                self.database[key]["value"] = value

    def set_stream_value(self, id,  key_val):
        with self.lock:
            value = {
                    id: {"fields": {}}
                    }
            for item in key_val:
                key, val in item
                value[id]["fields"][key] = val
            return value

    def set_expire(self, key, value, expire_time) -> bool:
        with self.lock:
            self.database[key] = {
                "type": DataTypes.STRING,
                "expire": True,
                "time": time.time() + expire_time,
                "value": value
            }

    def get_type(self, key) -> DataTypes | None:
        with self.lock:
            if not self._is_exist(key):
                return DataTypes.NONE

            return self.database[key]["type"]

    def get(self, key) -> DataTypes | None:
        with self.lock:
            if not self._is_exist(key):
                return None

            return self.database[key]["value"]

    def get_conditon(self, key) -> None:
        with self.lock:
            if not self._exist(key):
                return None

            return self.database[key].get("conditon", None)

    def delete(self, key):
        with self.lock:
            if self._is_exist(key):
                return None
            del self.database[key]

