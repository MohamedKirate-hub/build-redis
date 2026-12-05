import threading


class ClientsStorage:
    def __init__(self):
        self.database = {}
        self.lock = threading.Lock()

    def _is_exist(self, client_address) -> bool:
        return client_address in self.database

    def _is_active(self, client_address) -> bool:
        return (
            self._is_exist(client_address)
            and self.database[client_address]["active"]
        )

    def is_exist(self, client_address) -> bool:
        with self.lock:
            return self._is_exist(client_address)

    def is_active(self, client_address) -> bool:
        with self.lock:
            return self._is_active(client_address)

    def activate(self, client_address) -> bool:
        with self.lock:
            if not self._is_exist(client_address):
                self.set(client_address)

            self.database[client_address]["active"] = True
            return True

    def deactivate(self, client_address) -> bool:
        with self.lock:
            if not self._is_exist(client_address):
                return False

            self.database[client_address]["active"] = False
            return True

    def set(self, client_address) -> bool:
        with self.lock:
            if self._is_exist(client_address):
                return False

            self.database[client_address] = {
                "active": False,
                "queue": [],
                "watched": {}
            }
            return True

    def get(self, client_address):
        with self.lock:
            if not self._is_exist(client_address):
                return None

            return {
                "active": self.database[client_address]["active"],
                "queue": self.database[client_address]["queue"],
                "watched": self.database[client_address]["watched"]
            }

    def get_queue(self, client_address):
        with self.lock:
            if not self._is_exist(client_address):
                return None

            return self.database[client_address]["queue"]

    def add(self, client_address, item) -> bool:
        with self.lock:
            if not self._is_exist(client_address):
                return False

            self.database[client_address]["queue"].append(item)
            return True

    def discard(self, client_address) -> bool:
        with self.lock:
            if not self._is_exist(client_address):
                return False

            self.database[client_address] = {
                "active": False,
                "queue": [],
                "watched": {}
                }
            return True
    
    def clear_tracker(self, address) -> None:
        with self.lock:
            if not self._is_exist(address):
                return None

        self.database[address]["watched"] = {}

    def delete(self, address) -> bool:
        with self.lock:
            if not self._is_exist(address):
                return False

            del self.database[address]
            return True

    def tracking(self, address, key, version):
        with self.lock:
            self.database[address]["watched"][key] = version

    def unwatch(self, client_address):
        pass
