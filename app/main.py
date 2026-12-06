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
    if master_address:
        local_host, port = args.replicaof.split()
        master_address = (local_host, int(port))

    server = Server("localhost", args.port, master_address)
    server.start_server()

if __name__ == "__main__":
    main()
