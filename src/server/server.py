from src.parser.parser import RedisParser
import threading
import socket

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
        # redis_exec = RedisExecution(conn, self.database,
        #                             client_data)
        while True:
            data = conn.recv(1024)
            if not data:
                break
            args = self.redis_parser.parse_array(data)
            # redis_exec.exec_command(args)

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