"""A small WebSocket client over an open socket, standard library only. It sends and reads JSON messages.
chrome.py uses it for the local browser and voice.py for the one voice service the owner approved."""
import base64
import json
import os
import struct


class Link:
    def __init__(self, sock, host, path, headers=None, name="The server"):
        self.sock, self.name = sock, name
        key = base64.b64encode(os.urandom(16)).decode()
        extra = "".join(f"{k}: {v}\r\n" for k, v in (headers or {}).items())
        sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                      f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n{extra}\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            byte = sock.recv(1)
            if not byte or len(head) > 65536:
                raise ValueError(f"{name} closed the connection")
            head += byte
        status = head.split(b"\r\n")[0]
        if b" 101 " not in status + b" ":
            raise ValueError(f"{name} refused the connection ({status.decode('latin1')[:60]})")

    def _read(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(min(n - len(buf), 1 << 20))
            if not chunk:
                raise ValueError(f"{self.name} closed the connection")
            buf += chunk
        return bytes(buf)

    def receive(self):
        message = bytearray()
        while True:
            b1, b2 = self._read(2)
            size = b2 & 127
            if size == 126:
                size = struct.unpack(">H", self._read(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(size)
            opcode = b1 & 15
            if opcode == 9:  # ping
                self._frame(payload, 10)
                continue
            if opcode == 10:  # pong
                continue
            if opcode == 8:
                raise ValueError(f"{self.name} closed the connection")
            message += payload
            if b1 & 128:
                return json.loads(message)

    def send(self, value):
        self._frame(json.dumps(value).encode(), 1)

    def _frame(self, payload, opcode):
        mask = os.urandom(4)
        size = len(payload)
        head = bytes([128 | opcode]) + (bytes([128 | size]) if size < 126 else
                                        bytes([254]) + struct.pack(">H", size) if size < 65536 else
                                        bytes([255]) + struct.pack(">Q", size))
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def close(self):
        self.sock.close()
