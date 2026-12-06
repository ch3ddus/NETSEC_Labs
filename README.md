# Network Security Labs

Coursework from four Network Security lab sessions. The first lab builds services across several network protocols. The other three use packet captures to study how applications, Wi-Fi clients, and Bluetooth Low Energy devices communicate. Each lab folder groups the source code, captures, configuration files, or walkthroughs for its tasks.

## Lab 1 · Network services

| Task | Work completed |
| --- | --- |
| [1. TCP line server](Lab1/Task1) | Built a Python server for newline-delimited commands, with a shared key-value store that supports concurrent clients. |
| [2. HTTP API](Lab1/Task2) | Implemented an in-memory HTTP API and handled request validation, content types, and response status codes. |
| [3. HTTPS and mutual TLS](Lab1/Task3) | Set up HTTPS with secure session cookies and a separate mutual TLS endpoint that validates client certificates. |
| [4. QUIC and HTTP/3](Lab1/Task4) | Implemented HTTP/3 over QUIC, advertised HTTP/3 from the TCP endpoint, and checked request-body integrity. |
| [5. Tor onion service](Lab1/Task5) | Configured a Tor v3 onion service with client authorization and shared application state across endpoints. |

## Lab 2 · Traffic fingerprinting

| Task | Work completed |
| --- | --- |
| [1. Client identification behind NAT](Lab2/Task%201) | Used a login request as a reference, compared TCP SYN fingerprints in Wireshark, and assembled the matching HTTP trace fragments. |
| [2. Application identification with JA4](Lab2/Task%202) | Compared TLS ClientHello fingerprints to identify related connections across two hosts and reassembled the fragments from the TLS server names. |

## Lab 3 · Wi-Fi security

| Task | Work completed |
| --- | --- |
| [1. WPA2 capture analysis](Lab3/Task1) | Identified the target access point and reviewed the EAPOL handshakes. Examined the decoded traffic to locate the relevant intranet request. |
| [2. Key reinstallation and nonce reuse](Lab3/Task2) | Reviewed handshake retransmissions and CCMP packet numbers. Used the capture observations as the basis for the subsequent Python analysis. |

## Lab 4 · Bluetooth Low Energy

| Task | Work completed |
| --- | --- |
| [1. Sensor log reconstruction](Lab4/Task1) | Found the sensor's GATT log notifications in Wireshark and used Python and Scapy to reconstruct the log from numbered fragments. |
| [2. Smart lock protocol analysis](Lab4/Task2) | Traced the BLE exchange between the lock and its app. Used the capture to guide two Python scripts for checking message-format assumptions and communicating with the lab checker. |

The task folders in Labs 2–4 include PDF walkthroughs alongside their captures. The [final report](report_template.docx) documents the work across all four sessions.
