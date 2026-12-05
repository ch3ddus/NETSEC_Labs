import socket
import re
import struct
import zlib

# Configuration parameters
PORT = 9101
COMMAND_HANDLE = "002d"      # ATT Write Request handle from Frame 19
CHALLENGE_HANDLE = "002a"    # ATT Notification handle from Frame 18[cite: 9]

# Reference payload values extracted from Wireshark capture
KNOWN_CHALLENGE = bytes.fromhex("32551b06")              # Frame 18 (Notification)[cite: 9]
KNOWN_CIPHERTEXT = bytes.fromhex("985ce5b5756b9fa6bd341c") # Frame 19 (Write Request)[cite: 10]

OPCODE_UNLOCK = 0x01

# Counter value corresponding to the capture reference frame.
# Change to 1 (or 2) if the integrity check fails on the test server.
KNOWN_COUNTER_PCAP = 0

# Starting counter for live connections (must strictly exceed any counter in the capture)
CURRENT_COUNTER = 100


def derive_xor_key(opcode: int, counter: int, challenge: bytes, ciphertext: bytes) -> bytes:
    """
    Derives the 11-byte XOR encryption key by XORing the expected 11-byte plaintext
    [Opcode (1B) + Counter (2B Big-Endian) + Challenge (4B) + CRC-32 (4B Big-Endian)]
    with the captured reference ciphertext.
    """
    header = struct.pack(">BH", opcode, counter) + challenge
    crc = zlib.crc32(header) & 0xFFFFFFFF
    plaintext = header + struct.pack(">I", crc)
    return bytes([p ^ c for p, c in zip(plaintext, ciphertext)])


# Dynamically compute the 11-byte XOR key
XOR_KEY = derive_xor_key(OPCODE_UNLOCK, KNOWN_COUNTER_PCAP, KNOWN_CHALLENGE, KNOWN_CIPHERTEXT)


def build_frame(challenge_bytes: bytes, counter: int) -> str:
    """
    Constructs an 11-byte plaintext frame for a incoming challenge and encrypts it using XOR_KEY.
    Returns a 22-character hex string.
    Layout: Opcode (1B) + Counter (2B) + Challenge (4B) + CRC-32 (4B)
    """
    header = struct.pack(">BH", OPCODE_UNLOCK, counter) + challenge_bytes
    crc = zlib.crc32(header) & 0xFFFFFFFF
    plaintext = header + struct.pack(">I", crc)
    ciphertext = bytes([p ^ k for p, k in zip(plaintext, XOR_KEY)])
    return ciphertext.hex()


def run_bridge_server():
    """
    Starts the line-based 'BLE over TCP' bridge server listening on port 9101.
    """
    global CURRENT_COUNTER

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", PORT))
    server.listen(5)

    print(f"[*] Target Command Handle: 0x{COMMAND_HANDLE}")
    print(f"[*] Derived 11-byte XOR Key: {XOR_KEY.hex()}")
    print(f"[*] TCP Server listening on 0.0.0.0:{PORT}...\n")

    while True:
        conn, addr = server.accept()
        print(f"[+] Connection established from {addr}")

        try:
            # Step 1: Read NOTIFY line: "NOTIFY 0x<handle> <8_hex_digits>"
            raw_data = conn.recv(1024).decode("utf-8").strip()
            print(f"<- Received: {raw_data}")

            match = re.search(r"NOTIFY\s+0x([0-9a-fA-F]+)\s+([0-9a-fA-F]{8})", raw_data)
            if match:
                recv_handle, challenge_hex = match.groups()
                challenge_bytes = bytes.fromhex(challenge_hex)

                # Increment counter for each attempt to exceed previous counters
                CURRENT_COUNTER += 1

                # Generate encrypted payload hex string (22 hex characters)
                frame_hex = build_frame(challenge_bytes, CURRENT_COUNTER)

                # Step 2: Send WRITE response line
                response = f"WRITE 0x{COMMAND_HANDLE} {frame_hex}\n"
                print(f"-> Sent:     {response.strip()}")
                conn.sendall(response.encode("utf-8"))

                # Step 3: Receive status confirmation notification from lock
                conn.settimeout(5.0)
                status_line = conn.recv(1024).decode("utf-8").strip()
                print(f"<- Status:   {status_line}\n")

        except Exception as err:
            print(f"[!] Session ended or timed out: {err}\n")
        finally:
            conn.close()


if __name__ == "__main__":
    run_bridge_server()