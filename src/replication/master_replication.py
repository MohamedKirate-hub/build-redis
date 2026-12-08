import base64

class MasterReplicationManager:
    def __init__(self):
        self.replica = {}
        self.empty_rdb_content = ("UkVESVMwMDEx+glyZWRpcy12ZXIFNy4yLjD6CnJlZGlzLWJpdHPAQPoFY3RpbW"
                          "XCbQi8ZfoIdXNlZC1tZW3CsMQQAPoIYW9mLWJhc2XAAP/wbjv+wP9aog==")
        self.empty_rdb = str(base64.b64decode(self.empty_rdb_content))
        self.repl_id = "8371b4fb1155b71f4a04d3e1bc3e18c4a990aeeb"

    def manager(self, address, args) -> bytes:
        self.commands = {
            "REPLCONF": self.replconf,
            "PSYNC": self.psync,
        }
        cmd = args[0]
        handler = self.commands.get(cmd)
        return handler(address, args)

    def replconf(self, address, args) -> bytes:
        subcmd = args[1]
        if subcmd == "listening-port":
            port = int(args[2])
            self.replica[address] = {
                "host": address[0],
                "port": port,
                "capa": set(),
                "offset": 0,
            }
            return b"+OK\r\n"

        if subcmd == "capa":
            capa = args[2]
            self.replica[address]["capa"].add(capa)
            return b"+OK\r\n"

    def psync(self, address, args) -> bytes:
        rdb_response = f"${len(self.empty_rdb)}\r\n{self.empty_rdb}".encode()
        print(rdb_response)
        return (b"+FULLRESYNC " + str(self.repl_id).encode() + b" 0\r\n",
                rdb_response)
        
