import asyncio

async def handle_input(writer):
    # read from terminal and send to server
    loop = asyncio.get_event_loop()
    while True:
        msg = await loop.run_in_executor(None, input, "> ")
        writer.write((msg + "\n").encode())
        await writer.drain()

async def handle_server(reader):
    # recieve and print messages from the server
    while True:
        data = await reader.readline()
        if not data:
            print("Disconnected from the server.")
            break
        print(data.decode().rstrip())

async def main():
    host = "127.0.0.1"
    port = 8888

    print(f"Connecting to chat server at {host}:{port}...")
    reader, writer = await asyncio.open_connection(host, port)
    print("Connected!! Type /create or /join <code> to begin.\n")

    await asyncio.gather(
        handle_input(writer),
        handle_server(reader)
    )

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nClient Closed")
