#!/usr/bin/env python3
"""Den stulna julen - liten lokal server.

Startar spelet på Macen och låter mobiler på samma wifi bli handkontroller.
Kör:  python3 server.py   (eller dubbelklicka på "Starta spelet.command")
Spelet:      http://localhost:8080          (testversionen: http://localhost:8088/?test)
Mobilen:     http://<datorns-ip>:8080/pad   (QR-kod finns i spelet under knappen "Mobil")
Tv:n:        http://<datorns-ip>:8080       i tv:ns webbläsare ("Starta för tv.command" öppnar inget fönster på Macen)
Flaggor:     --test (öppna testversionen), --tv (inget fönster på Macen), --no-browser
Bara Pythons standardbibliotek används.
"""
import base64
import hashlib
import json
import mimetypes
import os
import socket
import struct
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
clients = {}          # socket -> {"role": "game"|"pad", "lock": Lock}
LAST_HUD = ""         # senaste meddelandet från spelet till mobilerna
clients_lock = threading.Lock()
# Fasta portar, så att bokmärken på tv:n alltid stämmer. Testversionen har en egen port så att den
# sparar för sig (webbläsare sparar per adress och port).
PORT = 8080
TEST_PORT = 8088


CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# Egen Chrome-profil för spelet, så att fönstret alltid öppnas som ett eget appfönster
CHROME_PROFILE = os.path.expanduser("~/Library/Application Support/Den stulna julen/Chrome")
# testversionen (--test) har en egen profil, så att den inte rör det riktiga spelets sparade luckor
CHROME_PROFILE_TEST = os.path.expanduser("~/Library/Application Support/Den stulna julen/Chrome test")
TEST = "--test" in sys.argv
TV = "--tv" in sys.argv
# Macen räknar inte mobilernas knapptryck som användning och somnar annars mitt i spelet.
# Den hålls vaken så länge någon spelar, och så här många sekunder efteråt.
AWAKE_HOLD = 15 * 60
last_active = time.monotonic()


def mark_active():
    global last_active
    last_active = time.monotonic()


def keep_awake():
    """Håller Macen och skärmen vakna medan spelet används (caffeinate finns bara på Mac)."""
    proc = None
    while True:
        active = time.monotonic() - last_active < AWAKE_HOLD
        if active and (proc is None or proc.poll() is not None):
            try:
                # -w: släpper själv om servern stängs
                proc = subprocess.Popen(["/usr/bin/caffeinate", "-d", "-i", "-w", str(os.getpid())])
            except OSError:
                return
        elif not active and proc is not None:
            proc.terminate()
            proc.wait()
            proc = None
        time.sleep(5)


def open_game(url):
    """Öppnar spelet i ett eget Chrome-fönster utan adressfält och flikar (appläge).
    Då kan man välja just det fönstret när man AirPlay:ar till tv:n.
    Finns inte Chrome öppnas vanliga webbläsaren i stället."""
    if os.path.exists(CHROME):
        try:
            subprocess.Popen(
                [CHROME, f"--app={url}", f"--user-data-dir={CHROME_PROFILE_TEST if TEST else CHROME_PROFILE}",
                 "--window-size=1280,760", "--no-first-run", "--no-default-browser-check",
                 "--autoplay-policy=no-user-gesture-required"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    webbrowser.open(url)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def ws_send(sock, text):
    data = text.encode("utf-8")
    header = bytearray([0x81])
    n = len(data)
    if n < 126:
        header.append(n)
    elif n < 65536:
        header.append(126)
        header += struct.pack(">H", n)
    else:
        header.append(127)
        header += struct.pack(">Q", n)
    info = clients.get(sock)
    lock = info["lock"] if info else threading.Lock()
    with lock:
        sock.sendall(bytes(header) + data)


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError
        buf += chunk
    return buf


def ws_recv(sock):
    """Returnerar (opcode, payload)."""
    b1, b2 = recv_exact(sock, 2)
    opcode = b1 & 0x0F
    n = b2 & 0x7F
    if n == 126:
        n = struct.unpack(">H", recv_exact(sock, 2))[0]
    elif n == 127:
        n = struct.unpack(">Q", recv_exact(sock, 8))[0]
    mask = recv_exact(sock, 4) if b2 & 0x80 else None
    data = recv_exact(sock, n) if n else b""
    if mask:
        data = bytes(c ^ mask[i % 4] for i, c in enumerate(data))
    return opcode, data


def broadcast(role, text):
    with clients_lock:
        targets = [s for s, c in clients.items() if c["role"] == role]
    for s in targets:
        try:
            ws_send(s, text)
        except OSError:
            pass


def pad_url(port=None):
    return f"http://{lan_ip()}:{port or PORT}/pad"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # håll terminalen ren

    def do_GET(self):
        mark_active()
        path = unquote(urlparse(self.path).path)
        if path == "/ws" and self.headers.get("Upgrade", "").lower() == "websocket":
            return self.websocket()
        if path in ("/", ""):
            path = "/index.html"
        if path in ("/pad", "/pad/"):
            path = "/pad.html"
        full = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
        if not full.startswith(ROOT) or not os.path.isfile(full):
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        with open(full, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(full)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # Reservväg för mobiler där WebSocket inte går igenom: vanliga HTTP-anrop
        path = unquote(urlparse(self.path).path)
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length) if length else b""
        if path == "/input" and body:
            mark_active()
            broadcast("game", body.decode("utf-8", "replace"))
        # svaret innehåller det senaste spelet sa till mobilerna (knapparnas utseende)
        reply = LAST_HUD.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(reply)

    def websocket(self):
        global LAST_HUD
        key = self.headers.get("Sec-WebSocket-Key", "")
        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        self.wfile.flush()
        sock = self.connection
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        query = urlparse(self.path).query
        role = "game" if "role=game" in query else "pad"
        with clients_lock:
            clients[sock] = {"role": role, "lock": threading.Lock()}
        try:
            if role == "game":
                ws_send(sock, json.dumps({"t": "info", "url": pad_url(self.server.server_address[1])}))
            while True:
                op, data = ws_recv(sock)
                if op == 8:
                    break
                if op == 9:
                    with clients[sock]["lock"]:
                        sock.sendall(bytes([0x8A, len(data)]) + data)
                    continue
                if op == 1 and role == "pad":
                    mark_active()
                    broadcast("game", data.decode("utf-8", "replace"))
                elif op == 1 and role == "game":
                    LAST_HUD = data.decode("utf-8", "replace")
                    broadcast("pad", LAST_HUD)
        except (ConnectionError, OSError):
            pass
        finally:
            with clients_lock:
                clients.pop(sock, None)
            self.close_connection = True


def our_game_on(port):
    """Svarar Den stulna julen redan på porten? Då är spelet igång i ett annat fönster."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5) as c:
            c.sendall(b"GET / HTTP/1.0\r\nHost: localhost\r\n\r\n")
            data = b""
            while len(data) < 200000:
                chunk = c.recv(65536)
                if not chunk:
                    break
                data += chunk
        return b"Den stulna julen" in data
    except OSError:
        return False


def bind(first, last):
    for port in range(first, last + 1):
        try:
            return ThreadingHTTPServer(("0.0.0.0", port), Handler), port
        except OSError:
            continue
    return None, None


def main():
    global PORT, TEST_PORT
    ip = lan_ip()
    if our_game_on(PORT) and our_game_on(TEST_PORT):
        # redan igång (t.ex. startat från en annan startfil): öppna bara fönstret
        url = f"http://localhost:{TEST_PORT}/?test" if TEST else f"http://localhost:{PORT}"
        print()
        print("  Den stulna julen är redan igång.")
        print(f"  Tv:n:     http://{ip}:{PORT}      (testversionen: http://{ip}:{TEST_PORT}/?test)")
        print()
        if not TV and "--no-browser" not in sys.argv:
            open_game(url)
        return
    if our_game_on(PORT):
        # en äldre server kör spelet men inte testporten: starta bara den här
        server, _ = bind(8088, 8099)
        test_server = None
        if server:
            TEST_PORT = server.server_address[1]
            server.daemon_threads = True
            threading.Thread(target=keep_awake, daemon=True).start()
            print()
            print("  Den stulna julen var redan igång. Testversionen startades nu också.")
            print(f"  Tv:n:     http://{ip}:{PORT}")
            print(f"  Test:     http://{ip}:{TEST_PORT}/?test")
            print()
            if TEST and not TV and "--no-browser" not in sys.argv:
                threading.Timer(0.8, lambda: open_game(f"http://localhost:{TEST_PORT}/?test")).start()
            elif not TEST and not TV and "--no-browser" not in sys.argv:
                open_game(f"http://localhost:{PORT}")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            return
    server, PORT = bind(8080, 8087)
    test_server, TEST_PORT = bind(8088, 8099)
    if not server or not test_server:
        print("Hittade ingen ledig port mellan 8080 och 8099.")
        sys.exit(1)
    for srv in (server, test_server):
        srv.daemon_threads = True
    threading.Thread(target=test_server.serve_forever, daemon=True).start()
    threading.Thread(target=keep_awake, daemon=True).start()
    game_url = f"http://localhost:{TEST_PORT}/?test" if TEST else f"http://localhost:{PORT}"
    print()
    print("  Den stulna julen är igång!" + ("  (TESTVERSION)" if TEST else ""))
    if not TV:
        print(f"  Spelet:   {game_url}")
    print(f"  Tv:n:     http://{ip}:{PORT}")
    print(f"  Test:     http://{ip}:{TEST_PORT}/?test")
    print(f"  Mobilen:  skanna QR-koden i spelet, eller öppna http://{ip}:{PORT}/pad")
    if PORT != 8080 or TEST_PORT != 8088:
        print("  OBS: porten var upptagen, så adressen är en annan än vanligt.")
    print("  (Mobiler och tv måste vara på samma wifi. Stäng det här fönstret för att avsluta.)")
    print()
    if not TV and "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: open_game(game_url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
