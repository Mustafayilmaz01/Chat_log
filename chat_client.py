import socket
import threading


def recv_thread(sock):
    buffer = ""
    try:
        while True:
            data = sock.recv(1024)
            if not data:
                print("Bağlantı kesildi.")
                break
            buffer += data.decode("utf-8")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue
                handle_server_line(line)
    except:
        print("Sunucu ile bağlantı hatası.")
    finally:
        try:
            sock.close()
        except:
            pass


def handle_server_line(line):
    if line.startswith("MSG "):
        parts = line.split(" ", 3)
        if len(parts) >= 4:
            ts = parts[1]
            nick = parts[2]
            text = parts[3]
            print(f"[{ts}] {nick}: {text}")
        else:
            print(line)
    elif line.startswith("PRIV "):
        parts = line.split(" ", 4)
        if len(parts) >= 5:
            ts = parts[1]
            sender = parts[2]
            target = parts[3]
            text = parts[4]
            print(f"[ÖZEL][{ts}] {sender} -> {target}: {text}")
        else:
            print(line)
    elif line.startswith("USERS "):
        users = line[6:].strip()
        print(f"Kullanıcılar: {users}")
    elif line.startswith("SYS "):
        text = line[4:]
        print(f"[SİSTEM] {text}")
    else:
        print(line)


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Kullanıcıdan sunucu bilgisi al
    host = input("Sunucu IP (enter=127.0.0.1): ").strip()
    if not host:
        host = "127.0.0.1"

    port_str = input("Port (5000=normal, 6000=relay): ").strip()
    if not port_str:
        port = 5000
    else:
        port = int(port_str)

    sock.connect((host, port))

    nick = input("Nick: ").strip()
    if not nick:
        nick = "user"

    sock.sendall(f"NICK {nick}\n".encode("utf-8"))

    # Receiver thread'i başlat
    t = threading.Thread(target=recv_thread, args=(sock,), daemon=True)
    t.start()

    # Kısa bir bekle - sunucudan nick kabul mesajı gelsin
    import time
    time.sleep(0.5)

    print("\nKomutlar:")
    print("  normal yazı -> herkese mesaj")
    print("  /w nick mesaj -> özel mesaj")
    print("  /list -> kullanıcı listesi")
    print("  /exit -> çıkış\n")

    try:
        while True:
            msg = input()
            if not msg:
                continue
            if msg == "/exit":
                sock.sendall("EXIT\n".encode("utf-8"))
                break
            elif msg == "/list":
                sock.sendall("LIST\n".encode("utf-8"))
            elif msg.startswith("/w "):
                parts = msg.split(" ", 2)
                if len(parts) < 3:
                    print("Kullanım: /w nick mesaj")
                    continue
                target = parts[1]
                text = parts[2]
                line = f"PRIV {target} {text}\n"
                sock.sendall(line.encode("utf-8"))
            else:
                line = f"MSG {msg}\n"
                sock.sendall(line.encode("utf-8"))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            sock.close()
        except:
            pass
        print("Çıkış yapıldı.")


if __name__ == "__main__":
    main()