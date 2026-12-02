from src.utils.utils import RedisUtils

class BaseCommandManager:
    def __init__(self, conn, address, database, clients_db):
        self.conn = conn
        self.address = address
        self.db = database
        self.clients_db = clients_db
        self.utils = RedisUtils(database)
        self.clients_db.set(self.address)

    def is_in_transaction(self):
        client_data = self.clients_db.get(self.address)
        return client_data["active"]

    def queue_command(self, data):
        self.client_store.add(self.client_address, data)
        return b"+QUEUED\r\n"
