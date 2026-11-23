import socket  # noqa: F401
import threading

def parse_arg(data: bytes):
    head, content = data.split(b"\r\n", 1)
    length = int(head[1:].decode())
    return content[:length].decode()

def parse_args(data: bytes):
    count = int(data[1:3].decode())
    args = data.split(b"\r\n")
    res = []
    print(args)
    for arg in args[1:count]:
        res.append(parse_arg(arg))
    return arg

def bulk_string(data: str):
    return (
        b"$"
        + str(len(data)).encode()
        + b"\r\n"
        + data.encode()
        + b"\r\n"
    )

def client_response(conn):
    while True:
        data = conn.recv(1024)
        if not data:
            break
        args = parse_args(data)
        if args[0].upper() == "ECHO":
            conn.sendall(bulk_string(args[1]))
        elif args[0].upper() == "PING":
            conn.sendall(b"+PONG\r\n")
    conn.close()

def main():
    with socket.create_server(("localhost", 6379), reuse_port=True) as server:
        while True:
            conn, _ = server.accept()
            threading.Thread(target=client_response, args=(conn,)).start()

if __name__ == "__main__":
    main()

