import socket
import threading
import time
import os
import random
from datetime import datetime

HOST = "0.0.0.0"
PORT = 5000

clients = {}        # nick -> socket
addresses = {}      # nick -> (ip, port)
last_messages = {}  # nick -> [timestamps]
muted_until = {}    # nick -> timestamp

total_messages = 0
current_clients = 0

lock = threading.Lock()

RATE_LIMIT_WINDOW = 5      # saniye
RATE_LIMIT_MAX = 10        # bu kadar mesajı geçerse
MUTE_SECONDS = 10          # şu kadar saniye sustur

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "chat.log")


def init_log():
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)
    with open(LOG_FILE, "a", encoding="utf-8"):
        pass


def log_line(line):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except:
        pass


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def send_line(sock, text):
    try:
        sock.sendall((text + "\n").encode("utf-8"))
    except:
        pass


def broadcast_from(sender_nick, text):
    global total_messages
    ts = now_str()
    msg = f"MSG {ts} {sender_nick} {text}"
    log_line(f"{ts} | PUBLIC | {sender_nick} -> ALL | {text}")

    with lock:
        total_messages += 1
        for nick, sock in clients.items():
            if nick != sender_nick:
                send_line(sock, msg)


def send_private(sender_nick, target_nick, text):
    global total_messages
    ts = now_str()
    log_line(f"{ts} | PRIVATE | {sender_nick} -> {target_nick} | {text}")

    with lock:
        total_messages += 1
        sock = clients.get(target_nick)

    if sock is not None:
        msg = f"PRIV {ts} {sender_nick} {target_nick} {text}"
        send_line(sock, msg)
    else:
        with lock:
            sender_sock = clients.get(sender_nick)
        if sender_sock:
            send_line(sender_sock, "SYS Kullanıcı bulunamadı veya çevrimdışı.")


def send_user_list():
    with lock:
        nicks = list(clients.keys())

    line = "USERS " + ",".join(nicks)

    log_line(line)

    for sock in clients.values():
        send_line(sock, line)


def check_rate_limit(nick):
    now = time.time()

    # Mute kontrolü
    mute_end = muted_until.get(nick)
    if mute_end is not None and now < mute_end:
        return False, True

    lst = last_messages.get(nick)
    if lst is None:
        lst = []
        last_messages[nick] = lst

    lst = [t for t in lst if now - t <= RATE_LIMIT_WINDOW]
    last_messages[nick] = lst

    lst.append(now)

    if len(lst) > RATE_LIMIT_MAX:
        muted_until[nick] = now + MUTE_SECONDS
        ts = now_str()
        log_line(f"{ts} | SYSTEM | SERVER -> {nick} | RATE_LIMIT_MUTE")
        return False, False

    return True, False


def handle_client(sock, addr):
    global current_clients

    send_line(sock, "SYS Nickini gir: NICK <isim>")
    buffer = ""
    nick = None

    try:
        while True:
            data = sock.recv(1024)
            if not data:
                break

            buffer += data.decode("utf-8")
            if "\n" not in buffer:
                continue

            line, buffer = buffer.split("\n", 1)
            line = line.strip()
            if not line:
                continue

            if line.startswith("NICK "):
                raw_nick = line[5:].strip()

                if not raw_nick:
                    send_line(sock, "SYS Boş nick geçersiz.")
                    continue

                with lock:
                    final_nick = raw_nick
                    while final_nick in clients:
                        final_nick = raw_nick + "_" + str(random.randint(100, 999))

                    clients[final_nick] = sock
                    addresses[final_nick] = addr
                    current_clients += 1
                    nick = final_nick

                send_line(sock, f"SYS Nick kabul edildi: {nick}")
                broadcast_from("SERVER", f"{nick} kanala katıldı.")
                send_user_list()
                break

            else:
                send_line(sock, "SYS Önce NICK komutuyla giriş yapmalısın.")

        if nick is None:
            return

        buffer = ""
        while True:
            data = sock.recv(1024)
            if not data:
                break

            buffer += data.decode("utf-8")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                if line == "EXIT":
                    send_line(sock, "SYS Bağlantı kapatılıyor...")
                    return

                if line == "LIST":
                    send_user_list()
                    continue

                if line.startswith("MSG "):
                    ok, was_muted = check_rate_limit(nick)
                    if not ok:
                        if was_muted:
                            send_line(sock, f"SYS Çok hızlı mesaj atıyorsun, {MUTE_SECONDS} saniye susturuldun.")
                        else:
                            send_line(sock, "SYS Hız limitini aştın, bir süre susturuldun.")
                        continue
                    text = line[4:].strip()
                    if text:
                        broadcast_from(nick, text)
                    continue

                if line.startswith("PRIV "):
                    ok, was_muted = check_rate_limit(nick)
                    if not ok:
                        if was_muted:
                            send_line(sock, f"SYS Çok hızlı mesaj atıyorsun, {MUTE_SECONDS} saniye susturuldun.")
                        else:
                            send_line(sock, "SYS Hız limitini aştın, bir süre susturuldun.")
                        continue
                    parts = line.split(" ", 2)
                    if len(parts) < 3:
                        send_line(sock, "SYS PRIV kullanımı: PRIV <nick> <mesaj>")
                        continue
                    target = parts[1]
                    text = parts[2]
                    send_private(nick, target, text)
                    continue

                send_line(sock, "SYS Bilinmeyen komut.")

    except ConnectionResetError:
        pass
    except Exception as e:
        print("Error:", e)
    finally:
        if nick is not None:
            with lock:
                if nick in clients:
                    del clients[nick]
                if nick in addresses:
                    del addresses[nick]
                current_clients -= 1

            broadcast_from("SERVER", f"{nick} kanaldan ayrıldı.")
            send_user_list()

        try:
            sock.close()
        except:
            pass


def stats_printer():
    while True:
        time.sleep(10)
        with lock:
            c = current_clients
            m = total_messages
            now = time.time()
            muted_count = sum(1 for t in muted_until.values() if t is not None and t > now)

        stats_text = f"[STATS] clients={c}, total_messages={m}, muted={muted_count}"
        print(stats_text)
        log_line(stats_text)


def main():
    init_log()
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((HOST, PORT))
    server_sock.listen(5)

    print(f"Chat server listening on {HOST}:{PORT}")

    threading.Thread(target=stats_printer, daemon=True).start()

    while True:
        try:
            client_sock, addr = server_sock.accept()
            print("New connection from", addr)
            threading.Thread(target=handle_client, args=(client_sock, addr), daemon=True).start()
        except KeyboardInterrupt:
            print("Server shutting down...")
            break
        except Exception as e:
            print("Error in accept:", e)

    server_sock.close()


if __name__ == "__main__":
    main()
