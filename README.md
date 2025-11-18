# Chat Project

**Student Number and Name:** 2021555071 — **Mustafa Yılmaz**

This project is a multi-component distributed communication system built using Python.
It includes a TCP-based chat server, console clients, a relay (proxy) module, and a real-time log monitoring interface implemented with HTTP + WebSocket.

All parts were designed to follow the style and structure of the official course materials.
The general architecture closely reflects the instructor's provided föy examples (TCP client/server, HTTP server, WebSocket echo, multicast/broadcast).

---

# Development and References

The system is constructed by combining concepts shown in the following official course materials:

### TCP Socket Examples  
(`01-ftp-server.py`, `02-ftp-client.py`, `03-ftp-upload.py`)  
→ Used for TCP socket operations, connection handling, and line-based messaging.

### WebSocket Echo Server/Client  
(`04a-ws-echo-server.py`, `04b-ws-echo-client.py`)  
→ Used for real-time bidirectional communication in the log monitor backend.

### HTTP Server Basics  
(`05a-ws-http-server.py`)  
→ Used for serving static HTML in the monitoring interface.

### Polling-Based Log Monitor  
(`06a-ws-poll.py`)  
→ Concept adapted to WebSocket-based streaming.

### Multicast / Broadcast Examples  
(`07a-mc-sender.py`, `07b-mc-receiver.py`, `08a-bc-sender.py`)  
→ Used for implementing message broadcast patterns in the TCP chat server.

All code modules were implemented and tested by me.  
AI tools were only used for minor formatting and UI layout assistance.

---

# Module Descriptions

---

## `chat_server.py` — **Core TCP Chat Server**

### Features
- Accepts multiple clients using **threading**.
- Requires nickname registration:
  ```
  NICK <username>
  ```
- Supports:
  - **Public messages** → `MSG <text>`
  - **Private messages** → `PRIV <user> <text>`
  - **Active user listing** → `LIST`
  - **Graceful disconnect** → `EXIT`
- Broadcasts:
  - User join/leave notifications  
  - Public/private messages  
  - Real-time user list updates (`USERS user1,user2,...`)

### Flood Control (Rate Limiting)
- Max **10 messages in 5 seconds**
- Violators muted for **10 seconds**
- Mute events are logged and notified to users

### Logging
All events are appended to:
```
logs/chat.log
```

### Periodic Stats
Every 10 seconds:
```
[STATS] clients=3, total_messages=14, muted=1
```

---

## `chat_client.py` — **Console-Based User Client**

- Prompts nickname  
- Sends public messages by typing  
- Private messages:
  ```
  /w username message
  ```
- List active users:
  ```
  /list
  ```
- Exit:
  ```
  /exit
  ```
- Background receiver thread for incoming server events

---

## `chat_relay.py` — **Proxy Module**

### Functionality
- Listens on **port 6000**
- Forwards all traffic **transparently** between client and main server
- **Only the first line is modified:**
  ```
  NICK selim
  ↓
  NICK *selim
  ```
- All other commands are forwarded without alteration  
- Demonstrates **line-editing proxy behavior**, required by Project02

This allows server logs and UI to indicate relay-based users clearly.

---

## `chat_http_ws.py` — **HTTP + WebSocket Log Monitor Backend**

### 1. HTTP Server (port 8000)
- Serves `chat_monitor.html`

### 2. WebSocket Server (port 8765)
- Watches `logs/chat.log`
- Streams new log lines to all connected dashboards
- Delivers:
  - Public messages  
  - Private messages  
  - System events  
  - User list updates  
  - Stats output  

---

## `chat_monitor.html` — **Real-time Log Monitoring Dashboard**

### UI Features
- Live message stream via WebSocket
- Color-coded logs (public/private/system)
- Highlighted join/leave events
- Right-side panel: Active user list
- Header: Live statistics  
- Filter controls (Public / Private / System / All)
- Auto-scroll + scroll lock  
- Friendly layout and readable design

---

# Installation & Operation

## Requirements
Python **3.10+**

Install WebSocket dependency:
```bash
pip install websockets
```

---

## Start Order (Recommended)

### 1) Start the Chat Server
```bash
python chat_server.py
```

### 2) (Optional) Start Relay
```bash
python chat_relay.py
```
- Relay listens on **6000**
- Adds `*` prefix to the nickname for relay clients  
- Connect to relay by choosing port **6000**

### 3) Start HTTP + WebSocket Monitor
```bash
python chat_http_ws.py
```

### 4) Open the Dashboard
```
http://localhost:8000
```

### 5) Launch Clients
```bash
python chat_client.py
```

---

# Messaging Protocol Summary

| Type | Format |
|------|--------|
| Nick Registration | `NICK mustafa` |
| Public Message | `MSG selam` |
| Private Message | `PRIV ayse merhaba` |
| List Users | `LIST` |
| Exit | `EXIT` |


# Rate Limiting

- Max 10 messages / 5 sec  
- Mute: 10 sec  
- Logged as:
```
2025-11-16 14:20:10 | SYSTEM | SERVER -> mustafa | RATE_LIMIT_MUTE
```

---

# Log Format

Example entries:
```
2025-11-16 14:02:23 | PUBLIC  | mustafa -> ALL  | selam
2025-11-16 14:10:02 | PRIVATE | mustafa -> ayse | merhaba
2025-11-16 14:15:45 | SYSTEM  | SERVER -> ALL   | mustafa kanala katıldı.
USERS mustafa,ayse,irem
[STATS] clients=3, total_messages=12, muted=0
```

---

# Project Structure

```
project02/
│   chat_server.py
│   chat_client.py
│   chat_relay.py
│   chat_http_ws.py
│   chat_monitor.html
│   README.md
│
└──media/
    └── Chat1.png
└── logs/
    └── chat.log
```

---

# Port Configuration 

| Component | Port | Protocol | Function |
|-----------|------|----------|----------|
| Chat Server | 5000 | TCP | Main chat server |
| Relay Server | 6000 | TCP | Proxy + adds `*` to NICK |
| HTTP Server | 8000 | HTTP | Serves monitor UI |
| WebSocket Server | 8765 | WS | Streams log to dashboard |

---

**Prepared by:**  
**Mustafa Yılmaz**  
Çukurova University – Department of Computer Engineering  
📧 mustafayadana001@gmail.com
