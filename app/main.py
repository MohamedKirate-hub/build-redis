from src.server.server import Server
import argparse
from src.server.arguments import ServerArguments

def main():
    # parser = argparse.ArgumentParser()
    # parser.add_argument("--port", default=6379)
    # parser.add_argument("--replicaof", default=None)

    # args = parser.parse_args()
    # PORT = int(args.port)
    # master_address = args.replicaof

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
