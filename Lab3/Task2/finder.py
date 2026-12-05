import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Load ciphertext files and known plaintext using absolute paths
with open(os.path.join(SCRIPT_DIR, "c1.bin"), "rb") as f1:
    c1 = f1.read()

with open(os.path.join(SCRIPT_DIR, "c2.bin"), "rb") as f2:
    c2 = f2.read()

with open(os.path.join(SCRIPT_DIR, "expense-form.txt"), "rb") as f_p1:
    p1 = f_p1.read()

flag_found = False

# Iterate through all possible byte offsets O where expense-form.txt starts inside C1
for offset in range(0, min(len(c1), 300)):
    max_len = min(len(c2) - offset, len(p1))
    if max_len <= 0:
        break

    # Reconstruct P2 at offset i: P2[offset + i] = C2[offset + i] ^ C1[offset + i] ^ p1[i]
    p2_reconstructed = bytes(
        c2[offset + i] ^ c1[offset + i] ^ p1[i]
        for i in range(max_len)
    )

    if b"netsec{" in p2_reconstructed:
        start = p2_reconstructed.find(b"netsec{")
        end = p2_reconstructed.find(b"}", start) + 1
        print(f"[+] FLAG FOUND (at offset {offset}):")
        print(p2_reconstructed[start:end].decode("utf-8", errors="ignore"))
        flag_found = True
        break

if not flag_found:
    print("[!] Flag not found via automatic offset matching. Dumping raw XOR stream candidates:")
    min_len = min(len(c1), len(c2))
    c1_xor_c2 = bytes(a ^ b for a, b in zip(c1[:min_len], c2[:min_len]))
    
    # Dump printable characters from C1 ^ C2 to inspect HTTP request structure manually
    printable = "".join(chr(b) if 32 <= b <= 126 else "." for b in c1_xor_c2)
    print(printable)