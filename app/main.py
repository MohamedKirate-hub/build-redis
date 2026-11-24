import socket  # noqa: F401
import threading

def read_line(data: bytes, pos: int):
    end = data.index(b"\r\n", pos)
    return int(data[pos:end]), end + 2

def parse_bulk_string(data: bytes, pos: int):
    if data[pos:pos+1] != b"$":
        raise ValueError("Expected bulk string")

    content_len, pos = read_line(data, pos + 1)

    if content_len == -1:
        return None, pos

    if content_len < -1:
        raise ValueError("Invalid bulk string length")

    end = pos + content_len
    if data[end: end+2] != b'\r\n':
        raise ValueError("Missing CRLF after bulk string")

    return data[pos:end].decode(encoding="utf-8"), end+2

def parse_array(data: bytes):
    if data[:1] != b"*":
        raise ValueError("Expected array")

    count, pos = read_line(data, 1)
    res = []
    for _ in range(count):
        content, pos = parse_bulk_string(data, pos)
        res.append(content)
    return res

def redis_commands(data: list, database: dict, conn):
    print(data)
    command = data[0].upper()
    if command == "SET":
        if len(data) == 2:
            raise ValueError()
        key, value = data[1:3]
        database[key] = value
        conn.sendall(b"+OK\r\n")
        
    elif command == "GET":
        value = database.get(data[1], None)
        if value is None:
            conn.sendall(b"$-1\r\n")
        else:
            conn.sendall(bulk_string(data[1]))

    elif command == "ECHO":
        conn.sendall(bulk_string(args[1]))

    elif args[0].upper() == "PING":
        conn.sendall(b"+PONG\r\n")

    return database

def bulk_string(data: str):
    return (
        b"$"
        + str(len(data)).encode()
        + b"\r\n"
        + data.encode()
        + b"\r\n"
    )

def client_response(conn):
    database = dict()
    while True:
        data = conn.recv(1024)
        if not data:
            break
        args = parse_array(data)
        database = redis_commands(args, database, conn)
    conn.close()

def main():
    with socket.create_server(("localhost", 6379), reuse_port=True) as server:
        while True:
            conn, _ = server.accept()
            threading.Thread(target=client_response, args=(conn,)).start()

if __name__ == "__main__":
    main()

