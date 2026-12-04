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
                "watched": {
                    "active": False,
                    "keys":{}
                }
            }
            return True

    def get(self, client_address):
        with self.lock:
            if not self._is_exist(client_address):
                return None

            return {
                "active": self.database[client_address]["active"],
                "queue": self.database[client_address]["queue"]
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
                "queue": []
            }
            return True

    def delete(self, client_address) -> bool:
        with self.lock:
            if not self._is_exist(client_address):
                return False

            del self.database[client_address]
            return True
    def _is_watch_active(self, client_address) -> bool:
        return self.database[client_address]["watched"]["active"]

    def watch_active(self, client_address):
        with self.lock:
            self.database[client_address]["watched"]["active"] = True


    def add_tracker(self, client_address, key):
        #if key not in key not in keys_version set 1
        # set a version at self.keys_tracker.get(key, 0) + 1 
        if key not in self.vbcc:
            self.vbcc

    def activate_watch(self, client_address):
        pass

    def unwatch(self, client_address):
        pass