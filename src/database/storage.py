from enum import Enum
import threading
import json
import time

class DataType(Enum):
    NONE = "none"
    STRING = "string"
    STREAM = "stream"
    LIST = "list"

class DataBaseManager:
    def __init__(self) -> None:
        self.database = {}
        self.versions = {}
        self.lock = threading.Lock()

    def _is_exist(self, key) -> bool:
        return key in self.database

    def is_exist(self, key) -> bool:
        self._is_expire(key)
        with self.lock:
            return key in self.database

    def _is_expire(self, key) -> None:
        with self.lock:
            if (self._is_exist(key)
                and self.database[key]['expire']):
                if time.time() >= self.database[key]['time']:
                    self._delete(key)


    def set(self, key, value) -> bool:
        with self.lock:
            self.database[key] = {
                "type": DataType.STRING,
                "expire": False,
                "value": value
            }
            self.versions[key] = self.versions.get(key, 0) + 1
            return True

    def set_list(self, key, value):
        with self.lock:
            if not self._is_exist(key):
                self.database[key] = {
                    "type": DataType.LIST,
                    "condition": threading.Condition(),
                    "value": []
                }
            if value is not None:
                self.database[key]['value'].extend(value)
            # self.versions[key] = self.versions.get(key, 0) + 1
    
    def set_stream(self, key, value=None) -> None:
        with self.lock:
            if not self._is_exist(key):
                self.database[key] = {
                        "type": DataType.STREAM,
                        "condition": threading.Condition(),
                        "value": []
                        }
            if value is not None:
                self.database[key]["value"].append(value)

    def set_stream_value(self, id,  key_val):
        with self.lock:
            value = {
                    id: {"fields": {}}
                    }
            for item in key_val:
                key, val = item
                value[id]["fields"][key] = val
            return value

    def set_expire(self, key, value, expire_time) -> bool:
        with self.lock:
            self.database[key] = {
                "type": DataType.STRING,
                "expire": True,
                "time": time.time() + expire_time,
                "value": value
            }

    def get_type(self, key) -> DataType | None:
        with self.lock:
            if not self._is_exist(key):
                return DataType.NONE

            return self.database[key]["type"]

    def get(self, key) -> DataType | None:
        with self.lock:
            if not self._is_exist(key):
                return None

            return self.database[key]["value"]

    def get_condition(self, key) -> None:
        with self.lock:
            return self.database[key].get("condition", None)

    def _delete(self, key):
        del self.database[key]

