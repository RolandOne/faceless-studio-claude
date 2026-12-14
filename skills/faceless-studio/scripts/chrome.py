#!/usr/bin/env python3
"""A small local Chrome driver over the DevTools protocol, standard library only.
Used to draw HTML, SVG, Canvas and WebGL pages frame by frame. Network access is blocked."""
import base64
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request

CANDIDATES = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")


def find():
    if os.environ.get("STUDIO_CHROME"):
        return os.environ["STUDIO_CHROME"]
    for path in CANDIDATES:
        if Path(path).exists():
            return path
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome"):
        if shutil.which(name):
            return shutil.which(name)
    return None


class Browser:
    def __init__(self, width, height, offline=True):
        exe = find()
        if not exe:
            raise ValueError("No local Chrome or Chromium found. Set STUDIO_CHROME or choose another method.")
        self.temp = tempfile.TemporaryDirectory()
        args = [exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.temp.name}",
                "--hide-scrollbars", "--mute-audio", "--force-device-scale-factor=1", "--no-first-run",
                "--disable-extensions", "--allow-file-access-from-files", "--force-color-profile=srgb",
                "--enable-unsafe-swiftshader", f"--window-size={width},{height}", "about:blank"]
        if offline:
            args.insert(1, "--host-resolver-rules=MAP * ~NOTFOUND")
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = Path(self.temp.name) / "DevToolsActivePort"
        for _ in range(200):
            if port_file.exists() and port_file.read_text().strip():
                break
            time.sleep(0.05)
        else:
            self.close()
            raise ValueError("Chrome did not start")
        port = int(port_file.read_text().split()[0])
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        pages = []
        for _ in range(100):
            pages = [p for p in json.load(opener.open(f"http://127.0.0.1:{port}/json/list")) if p["type"] == "page"]
            if pages:
                break
            time.sleep(0.05)
        path = pages[0]["webSocketDebuggerUrl"].split(f":{port}", 1)[1]
        self.sock = socket.create_connection(("127.0.0.1", port))
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.sock.recv(1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise ValueError("Chrome refused the control connection")
        self.next = 0
        self.events = []
        self.call("Page.enable")
        self.call("Runtime.enable")
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)

    def _read(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(min(n - len(buf), 1 << 20))
            if not chunk:
                raise ValueError("Chrome closed the connection")
            buf += chunk
        return bytes(buf)

    def _recv(self):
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
                self._send(payload, 10)
                continue
            if opcode == 8:
                raise ValueError("Chrome closed the connection")
            message += payload
            if b1 & 128:
                return json.loads(message)

    def _send(self, payload, opcode=1):
        mask = os.urandom(4)
        size = len(payload)
        head = bytes([128 | opcode]) + (bytes([128 | size]) if size < 126 else
                                         bytes([254]) + struct.pack(">H", size) if size < 65536 else
                                         bytes([255]) + struct.pack(">Q", size))
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def call(self, method, **params):
        self.next += 1
        self._send(json.dumps(dict(id=self.next, method=method, params=params)).encode())
        while True:
            message = self._recv()
            if message.get("id") == self.next:
                if "error" in message:
                    raise ValueError(f"{method}: {message['error'].get('message')}")
                return message["result"]
            self.events.append(message)

    def wait(self, event):
        while True:
            for i, message in enumerate(self.events):
                if message.get("method") == event:
                    del self.events[:i + 1]
                    return message
            self.events.append(self._recv())

    def open(self, page):
        self.events.clear()
        self.call("Page.navigate", url=Path(page).resolve().as_uri())
        self.wait("Page.loadEventFired")

    def js(self, expression):
        result = self.call("Runtime.evaluate", expression=expression, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in result:
            detail = result["exceptionDetails"]
            raise ValueError("Page error: " + (detail.get("exception", {}).get("description") or detail.get("text", "")))
        return result["result"].get("value")

    def shot(self, transparent=False, kind="png"):
        if transparent:
            self.call("Emulation.setDefaultBackgroundColorOverride", color=dict(r=0, g=0, b=0, a=0))
        params = dict(format=kind, captureBeyondViewport=False)
        if kind == "jpeg":
            params["quality"] = 95
        return base64.b64decode(self.call("Page.captureScreenshot", **params)["data"])

    def close(self):
        try:
            self.sock.close()
        except (AttributeError, OSError):
            pass
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.temp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
