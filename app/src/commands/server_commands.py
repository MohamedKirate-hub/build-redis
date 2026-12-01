import threading
from src.utils.utils import RedisUtils

class ServerManger:
    def __init__(self, conn, database: dict, client_data: dict):
        self.database = database
        self.conn = conn
        self.database_lock = threading.Lock()
        self.utils = RedisUtils(self.database)
        self.client_data = client_data

    def echo(self, data):
        message = data[1]
        return self.utils.bulk_string(message)

    def ping(self):
        return b"+OK\r\n"
