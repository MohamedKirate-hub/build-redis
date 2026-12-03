from src.server.server import Server

def main():
    server = Server("localhost", 6379)
    server.start_server()

if __name__ == "__main__":
    main()
