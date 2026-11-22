import socket  # noqa: F401
import threading

def client_response(conn):
    while True:
        data = conn.recv(1024)
        if not data:
            break
        conn.sendall(b"+PONG\r\n")
    conn.close()

def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    # Uncomment the code below to pass the first stage
    #
    with socket.create_server(("localhost", 6379), reuse_port=True) as server:
        conn, _ = server.accept()
        while True:
            threading.Thread(
                    target=client_response, args=(conn,)
                    ).start()

if __name__ == "__main__":
    main()

