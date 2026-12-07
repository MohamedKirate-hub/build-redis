class MasterReplicationManager:
    def __init__(self):
        self.replica = {}

    def manager(self, address, args):
        self.commands = {
            "REPLCONF": self.replconf
        }
        cmd = args[0]
        handler = self.commands.get(cmd)
        return handler(address, args)

    def replconf(self, address, args):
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
        