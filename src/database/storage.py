from enum import Enum
import threading
import json
import time

class DataTypes(Enum):
    STRING = "string"
    STREAM = "stream"

class DataBaseManager:
    def __init__(self) -> None:
        self.database = {}
        self.database_lock = threading.Lock()

    def _is_exist(self, key) -> bool:
        self._is_expire(key)
        return key in self.database

    def is_exist(self, key) -> bool:
        with self.database_lock:
            self._is_expire(key)
            return key in self.database

    def _is_expire(self, key) -> None:
        with self.database_lock:
            if (self._is_exist(key)
                and self.database[key]['expire']):
                if time.time() >= self.database[key]['time']:
                    self.delete(key)


    def set(self, key, value) -> bool:
        with self.database_lock:
            if not self._is_exist(key):
                self.database[key] = {
                    "type": DataTypes.STRING,
                    "expire": False,
                    "value": value
                }
            self.database[key]['value'] = value

    def set_expire(self, key, value, expire_time) -> bool:
        with self.database_lock:
            self.database[key] = {
                "type": DataTypes.STRING,
                "expire": True,
                "time": time.time() + expire_time / 1000,
                "value": value
            }

    def get_type(self, key) -> DataTypes | None:
        with self.database_lock:
            if not self._is_exist(key):
                return None
            return self.database[key]["type"]

    def get(self, key) -> DataTypes | None:
        with self.database_lock:
            if not self._is_exist(key):
                return None
            return self.database[key]["value"]

    def delete(self, key):
        with self.database_lock:
            if self._is_exist(key):
                return None
            del self.database[key]