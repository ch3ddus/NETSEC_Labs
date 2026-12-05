import socket
import threading

HOST = '0.0.0.0'
PORT = 9001

# In-memory key-value store shared by all client connections
store = {}

def process_command(line):
    """
    Parse one client command and return its newline-terminated response.
    """
    # Keep command parsing and store access in one place so each connection
    # handler can focus on exchanging lines with its client.
    # Remove trailing \n or \r\n while preserving spaces in command arguments
    line = line.rstrip('\r\n')
    
    # Reject empty command lines
    if not line:
        return "ERR\n"
        
    # Split once to separate the command from its arguments
    parts = line.split(' ', 1)
    command = parts[0]
    
    # 1. PING
    if command == "PING":
        return "PONG\n"
        
    # 2. ECHO <text>
    elif command == "ECHO":
        if len(parts) > 1:
            return parts[1] + "\n"
        else:
            return "ERR\n" # ECHO has no text
            
    # 3. SET <key> <value>
    elif command == "SET":
        if len(parts) > 1:
            # Split off the key while preserving spaces in the value
            subparts = parts[1].split(' ', 1)
            if len(subparts) == 2:
                key = subparts[0]
                value = subparts[1]
                store[key] = value
                return "OK\n"
        return "ERR\n" # SET is missing its arguments or the key/value separator
        
    # 4. GET <key>
    elif command == "GET":
        if len(parts) > 1:
            key = parts[1]
            # A key cannot contain spaces
            if ' ' in key:
                return "ERR\n"
            # Return the stored value or NOT_FOUND
            return store.get(key, "NOT_FOUND") + "\n"
        return "ERR\n" # GET has no key
        
    # Unknown command
    return "ERR\n"

def handle_client(conn, addr):
    """
    Read commands and send replies over one client connection.
    """
    print(f"[NEW CONNECTION] Client connected from {addr}")
    
    # This function is the worker for one connection. It keeps that client
    # connected across multiple commands and closes the socket on exit.
    # Wrap the TCP stream as ASCII text to read newline-delimited commands
    try:
        with conn.makefile('r', encoding='ascii') as infile, \
             conn.makefile('w', encoding='ascii') as outfile:
            
            # Read commands until the client closes its end of the stream
            for line in infile:
                # Pass this line to the shared command parser to build the reply
                response = process_command(line)
                
                # Flush each reply so the client receives it without waiting for the buffer to fill
                outfile.write(response)
                outfile.flush()
                
    except Exception as e:
        print(f"[ERROR] Connection to {addr} interrupted: {e}")
    finally:
        conn.close()
        print(f"[DISCONNECTED] Client {addr} disconnected")

def start_server():
    # Set up the listening socket and hand each accepted connection to
    # handle_client so an idle client cannot block new connections.
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"[START] TCP server listening on {HOST}:{PORT}")

    try:
        while True:
            # Wait for the next client connection
            conn, addr = server.accept()
            
            # Give this client its own thread so it can issue commands while new clients connect
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            # Daemon threads let the process exit even if clients are still connected
            thread.daemon = True 
            thread.start()
    except KeyboardInterrupt:
        print("\n[STOP] Shutting down the server...")
    finally:
        server.close()

if __name__ == "__main__":
    start_server()