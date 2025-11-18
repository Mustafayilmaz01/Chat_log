import socket
import threading

RELAY_HOST = "0.0.0.0"
RELAY_PORT = 6000

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5000


def forward_client_to_server(client_sock, server_sock):
    buffer = ""
    first_line = True
    try:
        while True:
            data = client_sock.recv(1024)
            if not data:
                break

            buffer += data.decode("utf-8")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                # İlk gelen komut NICK ise başına * koy
                if first_line and line.startswith("NICK "):
                    raw = line[5:].strip()
                    line = f"NICK *{raw}"
                first_line = False

                server_sock.sendall((line + "\n").encode("utf-8"))

    except:
        pass
    finally:
        try: server_sock.shutdown(socket.SHUT_WR)
        except: pass


def forward_server_to_client(server_sock, client_sock):
    try:
        while True:
            data = server_sock.recv(1024)
            if not data:
                break
            client_sock.sendall(data)
    except:
        pass
    finally:
        try: client_sock.shutdown(socket.SHUT_WR)
        except: pass


def handle_connection(client_sock, client_addr):
    print("Yeni relay bağlantısı:", client_addr)

    try:
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.connect((SERVER_HOST, SERVER_PORT))

        print("Relay -> Sunucu bağlantısı kuruldu:", client_addr)

        t1 = threading.Thread(target=forward_client_to_server,
                              args=(client_sock, server_sock), daemon=True)
        t2 = threading.Thread(target=forward_server_to_client,
                              args=(server_sock, client_sock), daemon=True)

        t1.start()
        t2.start()

        t1.join()
        t2.join()

    except Exception as e:
        print("Relay hata:", e)

    finally:
        try: client_sock.close()
        except: pass
        try: server_sock.close()
        except: pass


def main():
    relay_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    relay_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    relay_sock.bind((RELAY_HOST, RELAY_PORT))
    relay_sock.listen(5)

    print(f"Relay listening at {RELAY_HOST}:{RELAY_PORT}")

    try:
        while True:
            client_sock, addr = relay_sock.accept()
            threading.Thread(target=handle_connection,
                             args=(client_sock, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("Relay kapatılıyor...")
    finally:
        relay_sock.close()


if __name__ == "__main__":
    main()
