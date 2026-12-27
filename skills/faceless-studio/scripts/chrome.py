#!/usr/bin/env python3
"""A small local Chrome driver over the DevTools protocol, standard library only.
Used to draw HTML, SVG, Canvas and WebGL pages frame by frame. Network access is blocked."""
import base64
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request

from wire import Link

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
        self.link = Link(socket.create_connection(("127.0.0.1", port)), f"127.0.0.1:{port}", path, name="Chrome")
        self.next = 0
        self.events = []
        self.call("Page.enable")
        self.call("Runtime.enable")
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)

    def call(self, method, **params):
        self.next += 1
        self.link.send(dict(id=self.next, method=method, params=params))
        while True:
            message = self.link.receive()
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
            self.events.append(self.link.receive())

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
            self.link.close()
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
