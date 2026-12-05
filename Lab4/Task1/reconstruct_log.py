import re
import sys

from scapy.all import rdpcap
from scapy.layers.bluetooth import ATT_Hdr
from scapy.layers.bluetooth4LE import BTLE

CONNECTION_ACCESS_ADDRESS = 0xDA0E3CB8
NOTIFICATION_OPCODE = 0x1B
LOG_DATA_HANDLE = 0x0027


def reconstruct_log(capture_path):
    fragments = {}

    for packet in rdpcap(capture_path):
        if BTLE not in packet or ATT_Hdr not in packet:
            continue
        if packet[BTLE].access_addr != CONNECTION_ACCESS_ADDRESS:
            continue

        att_data = bytes(packet[ATT_Hdr])
        if len(att_data) < 5 or att_data[0] != NOTIFICATION_OPCODE:
            continue

        handle = int.from_bytes(att_data[1:3], "little")
        if handle != LOG_DATA_HANDLE:
            continue

        # The notification value begins with a two-byte sequence number.
        sequence = int.from_bytes(att_data[3:5], "little")
        fragment = att_data[5:]

        if sequence in fragments and fragments[sequence] != fragment:
            raise SystemExit(f"Conflicting fragments for sequence {sequence}.")

        fragments[sequence] = fragment

    if not fragments:
        raise SystemExit("No Log Data notifications found in the capture.")

    # Frame 233 confirms that this log starts at sequence zero.
    expected_sequences = range(max(fragments) + 1)
    missing_sequences = [
        sequence for sequence in expected_sequences if sequence not in fragments
    ]
    if missing_sequences:
        raise SystemExit(f"Missing sequences: {missing_sequences}")

    return b"".join(fragments[sequence] for sequence in expected_sequences)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python reconstruct_log.py <capture.pcap>")

    log = reconstruct_log(sys.argv[1])
    print(log.decode("utf-8", errors="replace"))

    flag = re.search(rb"netsec\{[^}\r\n]+\}", log)
    if flag:
        print(f"\nFlag: {flag.group().decode('utf-8', errors='replace')}")
    else:
        print("\nNo flag found in the reconstructed log.")


if __name__ == "__main__":
    main()