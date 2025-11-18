import asyncio
import secrets
import string
import time

# -----------------------------------------
# ROOM AND USER MANAGEMENT
# -----------------------------------------

class ChatServer:
    def __init__(self):
        self.rooms = {}          # { room_code : { members:set, last active } }
        self.user_rooms = {}     # { writer : room_code }

    def generate_room_code(self, length=6):
        alphabet = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(secrets.choice(alphabet) for _ in range(length))
            if code not in self.rooms:
                return code

    def create_room(self):
        code = self.generate_room_code()
        self.rooms[code] = {"members": set(), "last active": time.time()}
        return code

    def join_room(self, code, writer):
        if code not in self.rooms:
            return False
        self.rooms[code]["members"].add(writer)
        self.user_rooms[writer] = code
        self.rooms[code]["last active"] = time.time()
        return True

    def leave_room(self, writer):
        if writer not in self.user_rooms:
            return
        room_code = self.user_rooms.pop(writer)
        room = self.rooms.get(room_code)
        if room:
            room["members"].discard(writer)
            room["last active"] = time.time()

    async def broadcast(self, sender, message):
        room_code = self.user_rooms.get(sender)
        if not room_code:
            return
        for member in self.rooms[room_code]["members"]:
            if member != sender:
                member.write((message + "\n").encode())
                await member.drain()


# -----------------------------------------
# CONNECTION HANDLER
# -----------------------------------------

async def handle_client(reader, writer):
    addr = writer.get_extra_info('peername')
    print(f"[+] New connection from {addr}")

    writer.write(b"Welcome to the chat server!\nType /help for commands.\n")
    await writer.drain()

    server: ChatServer = handle_client.server
    username = f"user_{secrets.randbelow(1000)}"

    try:
        while True:
            data = await reader.readline()
            if not data:
                break

            message = data.decode().strip()
            if not message:
                continue

            # -------------------------------
            # COMMANDS
            # -------------------------------

            if message.startswith("/create"):
                code = server.create_room()
                server.join_room(code, writer)
                writer.write(f"Room created! Code: {code}\n".encode())
                await writer.drain()
                continue

            if message.startswith("/join"):
                parts = message.split(maxsplit=1)
                if len(parts) < 2:
                    writer.write(b"Usage: /join <room_code>\n")
                    await writer.drain()
                    continue

                code = parts[1].strip().upper()

                print("DEBUG /join: rooms =", list(server.rooms.keys()))
                print("DEBUG user tried to join:", code)

                if not server.join_room(code, writer):
                    writer.write(b"Room not found.\n")
                else:
                    writer.write(f"Joined room {code}!\n".encode())
                await writer.drain()
                continue

            # -------------------------------
            # NORMAL CHAT MESSAGE
            # -------------------------------

            if writer in server.user_rooms:
                await server.broadcast(writer, f"{username}: {message}")
            else:
                writer.write(b"You are not in a room. Use /create or /join first.\n")
                await writer.drain()

    except Exception as e:
        print(f"[!] Error with {addr}: {e}")

    finally:
        server.leave_room(writer)
        writer.close()
        await writer.wait_closed()
        print(f"[-] Connection closed from {addr}")


# -----------------------------------------
# SERVER ENTRY POINT
# -----------------------------------------

async def main():
    server = ChatServer()
    handle_client.server = server
    srv = await asyncio.start_server(handle_client, "0.0.0.0", 8888)
    print("Chat server running on port 8888")

    async with srv:
        await srv.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())
