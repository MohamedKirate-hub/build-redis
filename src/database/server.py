class ServerMetaData:
    def __init__(self, master_address):
        self.role = "master" if master_address is None else "slave"
        self.master_replid = "0" * 40
        self.master_repl_offset = 0
        self.master_host = None
        self.master_port = None
        if master_address:
            self.master_host, self.master_port = master_address

    def info(self) -> str:
        data = [
                f"role:{self.role}",
                f"master_replid:{self.master_replid}",
                f"master_repl_offset:{self.master_repl_offset}",
                ]
        return "\r\n".join(data)

    @property
    def is_master(self) -> bool:
        return self.master_port is None

