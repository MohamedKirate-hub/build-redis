import socket  # noqa: F401
import threading
import time

def database_checker(database):
    for key in list(database.keys()):
        if database[key]["expire_time"]:
            if time.time() >= database[key]["time"]:
                database.pop(key)
    return database

def create_value(data: list, database: dict):
    if len(data) == 5:
        key = data[1]
        value = data[2]
        expire_flag = data[3].upper()
        expire_time = int(data[4])
        if expire_flag == "PX":
            expire_time /= 1000
        database[key] = {
                "value": value,
                "expire_time": True,
                "time": time.time() + expire_time
                }

    elif len(data) == 3:
        key = data[1]
        value = data[2]
        database[key] = {
                "value": value,
                "expire_time": False
                }
    else:
        raise ValueError()
    return database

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
    command = data[0].upper()
    if command == "SET":
        if len(data) == 2:
            raise ValueError()
        database = create_value(data, database)
        conn.sendall(b"+OK\r\n")
        
    elif command == "GET":
        database = database_checker(database)
        value = database.get(data[1], None)
        if value is None:
            conn.sendall(b"$-1\r\n")
        else:
            value = value.get("value")
            conn.sendall(bulk_string(value))

    elif command == "ECHO":
        conn.sendall(bulk_string(data[1]))

    elif command == "PING":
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
        database = database_checker(database)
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

