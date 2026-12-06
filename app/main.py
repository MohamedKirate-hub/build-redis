from src.server.server import Server
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=6379)
    parser.add_argument("--replicaof", default=None)

    args = parser.parse_args()
    PORT = int(args.port)
    server = Server("localhost", PORT, args.replicaof)
    server.start_server()

if __name__ == "__main__":
    main()
