from src.server.server import Server
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=6379)
    args = parser.parse_args()
    PORT = int(args.port)
    server = Server("localhost", PORT)
    server.start_server()

if __name__ == "__main__":
    main()
