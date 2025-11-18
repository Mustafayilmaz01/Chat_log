import asyncio
import websockets
import http.server
import socketserver
import threading
import os

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "chat.log")

HTTP_PORT = 8000
WS_PORT = 8765

clients = set()
log_position = 0


class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.path = "/chat_monitor.html"
        return super().do_GET()


def start_http_server():
    with socketserver.TCPServer(("", HTTP_PORT), CustomHandler) as httpd:
        print(f"HTTP server running at http://localhost:{HTTP_PORT}")
        httpd.serve_forever()


async def ws_handler(websocket):
    clients.add(websocket)
    print("Yeni WebSocket istemcisi bağlandı.")
    try:
        # ilk bağlandığında logun son kısmını gönder
        last_lines = read_last_lines(50)
        for line in last_lines:
            await websocket.send(line)
        async for _ in websocket:
            # istemciden veri beklemiyoruz, sadece ayakta tutuyoruz
            pass
    except:
        pass
    finally:
        print("WebSocket istemcisi ayrıldı.")
        clients.remove(websocket)


async def broadcast_line(line):
    if not clients:
        return
    await asyncio.gather(*(ws.send(line) for ws in clients if ws.close_code is None))


def read_last_lines(n):
    """Log dosyasının son n satırını döndürür."""
    lines = []
    if not os.path.exists(LOG_FILE):
        return lines
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        lines = [l.rstrip("\n") for l in lines[-n:]]
    except:
        pass
    return lines


async def tail_log_task():
    global log_position
    while True:
        try:
            if not os.path.exists(LOG_FILE):
                await asyncio.sleep(1)
                continue
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                f.seek(log_position)
                new_data = f.read()
                if new_data:
                    log_position = f.tell()
                    for line in new_data.splitlines():
                        line = line.strip()
                        if line:
                            await broadcast_line(line)
        except:
            pass
        await asyncio.sleep(1)


async def main_ws():
    async with websockets.serve(lambda ws: ws_handler(ws), "0.0.0.0", WS_PORT):
        print(f"WebSocket server running at ws://localhost:{WS_PORT}")
        await tail_log_task()  # sonsuza kadar


if __name__ == "__main__":
    # HTTP sunucusunu ayrı bir thread'de başlat
    threading.Thread(target=start_http_server, daemon=True).start()

    # WebSocket ve log takip işini asyncio ile başlat
    asyncio.run(main_ws())
