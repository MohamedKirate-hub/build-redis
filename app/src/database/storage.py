from enum import Enum
import threading
import json

class DataTypes(Enum):
    STRING = "string"
    STREAM = "stream"

class DataBaseManager:
    def __init__(self) -> None:
        self.database = {}
        self.database_lock = threading.Lock()

    def is_exist(self, key) -> bool:
        if key not in self.database:
            return False
        return True

    def set(self, key, value, type: DataTypes) -> bool:
        with self.database_lock:
            if not self.is_exist(key):
                self.database[key] = {
                    "type": type,
                    "value": value
                }

    def set_expire(self, key, value, expire_time) -> bool:
        pass

    def get_type(self, key) -> DataTypes | None:
        if not self.is_exist(key):
            return None
        with self.database_lock:
            return self.database[key]["type"]

    def get(self, key) -> DataTypes | None:
        if not self.is_exist(key):
            return None
        with self.database_lock:
            return self.database[key]["value"]