import struct
import zlib

# Real parameters extracted from Wireshark packets
CHALLENGE_FRAME18 = bytes.fromhex("32551b06")                # Frame 18 (Notification)[cite: 9]
CIPHERTEXT_FRAME19 = bytes.fromhex("985ce5b5756b9fa6bd341c")  # Frame 19 (Write Request)[cite: 10]

def find_exact_parameters():
    print("[*] Searching for exact counter, CRC endianness, and XOR key...")
    
    # Try standard opcodes (0x01 for unlock)
    for opcode in [0x01, 0x00, 0x02]:
        # Try counter values from 0 to 65535
        for counter in range(65536):
            for endian in [">", "<"]:  # Big-Endian (>) and Little-Endian (<)
                # 1. Header: Opcode (1B) + Counter (2B) + Challenge (4B)
                fmt_hdr = f"{endian}BH"
                header = struct.pack(fmt_hdr, opcode, counter) + CHALLENGE_FRAME18
                
                # 2. Compute CRC-32 checksum
                crc = zlib.crc32(header) & 0xFFFFFFFF
                fmt_crc = f"{endian}I"
                plaintext = header + struct.pack(fmt_crc, crc)
                
                # 3. Derive XOR key
                key = bytes([p ^ c for p, c in zip(plaintext, CIPHERTEXT_FRAME19)])
                
                # Consistency check: XORing ciphertext at positions 3-6 with key[3:7]
                # must match the original challenge bytes
                derived_challenge = bytes([c ^ k for c, k in zip(CIPHERTEXT_FRAME19[3:7], key[3:7])])
                
                if derived_challenge == CHALLENGE_FRAME18:
                    print(f"\n[+] MATCH FOUND!")
                    print(f"    Opcode: 0x{opcode:02x}")
                    print(f"    Counter in pcap: {counter}")
                    print(f"    Endianness: {'Big-Endian (>)' if endian == '>' else 'Little-Endian (<)'}")
                    print(f"    Derived XOR Key (11 bytes): {key.hex()}")
                    return opcode, counter, endian, key

    print("[-] No matching parameters found. Check challenge and ciphertext hex values.")
    return None

if __name__ == "__main__":
    find_exact_parameters()