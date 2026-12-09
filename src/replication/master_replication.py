import base64


class MasterReplicationManager:
    def __init__(self, db, clients_db, metadata):
        self.db = db
        self.clients_db = clients_db
        self.metadata = metadata

        self.replicas = {}
        self.empty_rdb_content = ("UkVESVMwMDEx+glyZWRpcy12ZXIFNy4yLjD6CnJlZGlzLWJpdHPAQPoFY3RpbW"
                          "XCbQi8ZfoIdXNlZC1tZW3CsMQQAPoIYW9mLWJhc2XAAP/wbjv+wP9aog==")
        self.empty_rdb = base64.b64decode(self.empty_rdb_content)
        self.repl_id = "8371b4fb1155b71f4a04d3e1bc3e18c4a990aeeb"

    def _encode_command(self, command) -> bytes:
        response = f"*{len(command)}\r\n".encode()
        for key in command:
            response += f"${str(len(key))}\r\n{key}\r\n".encode()
        return response

    def manager(self, conn, address, args) -> bytes:
        self.commands = {
            "REPLCONF": self.replconf,
            "PSYNC": self.psync,
        }
        cmd = args[0]
        handler = self.commands.get(cmd)
        return handler(conn, address, args)

    def replconf(self, conn, address, args) -> bytes:
        subcmd = args[1]
        if subcmd == "listening-port":
            port = int(args[2])
            self.replicas[address] = {
                "host": address[0],
                "port": port,
                "conn": conn,
                "capa": set(),
                "offset": 0,
            }
            return b"+OK\r\n"

        if subcmd == "capa":
            capa = args[2]
            self.replicas[address]["capa"].add(capa)
            return b"+OK\r\n"

    def psync(self, conn, address, args) -> bytes:
        rdb_response = f"${len(self.empty_rdb)}\r\n".encode() + self.empty_rdb
        return (b"+FULLRESYNC " + str(self.repl_id).encode() + b" 0\r\n",
                rdb_response)
    
    def propagate(self, conn, address, args) -> None:
        request = self._encode_command(args)
        for key in self.replicas:
            conn = self.replicas[key]["conn"]
            conn.sendall(request)

