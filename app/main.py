from src.server.server import Server
from src.server.arguments import ServerArguments

def main():
    args = ServerArguments()
    port = args.port
    master_address = args.replicaof
    if master_address:
        local_host, master_port = master_address.split()
        master_address = (local_host, int(master_port))

    server = Server("localhost", port, master_address)
    server.start_server()

if __name__ == "__main__":
    main()
