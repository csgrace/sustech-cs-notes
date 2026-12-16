# Lab 1 : Packet Sniffing and Wireshark

魏宇晴  12311043

## Question 1 ：Carefully read the lab instructions and finish all tasks above.
All done. 


## Question 2 ： If a packet is highlighted by black, what does it mean for the packet?
In Wireshark, a packet highlighted in black means it is a TCP packet identified by the default coloring rules as having a problem. The lab manual uses an out-of-order TCP packet as an example, and in practice such packets commonly turn out to be retransmissions, duplicate ACKs, or other “Bad TCP” conditions that Wireshark detects and points out through its TCP expert information.

## Question 3 ： What is the filter command for listing all outgoing http traffic?

`http && ip.src == [Your_IP_Address]`

`http` restricts the display to HTTP packets, and `ip.src == [Your_IP_Address]` keeps only those packets whose source address is your host's IP — i.e., the traffic leaving your computer. 

Alternatively, `http.request` also works: HTTP traffic has two directions — requests (GET, POST, …) go out from your browser to the server, while responses come back, so `http.request` keeps only the outgoing request half.

## Question 4 ： Why does DNS use Follow UDP Stream while HTTP use Follow TCP Stream?
Reason: This difference stems from the fundamental transport layer protocols used by each application layer protocol.

| Protocol | Transport Protocol | Reason for Stream Type |
| --- | --- | --- |
| DNS | Primarily UDP | DNS queries and responses are typically short, single request–reply transactions. UDP is connectionless, has lower overhead, and is faster for these small exchanges, making it ideal for most DNS operations. |
| HTTP | TCP | HTTP involves the reliable transfer of potentially large amounts of data (e.g., web pages, images). TCP is connection-oriented and provides reliability, error-checking, and guaranteed in-order delivery, which are essential for a complete and correct web page. |

The "Follow UDP/TCP Stream" feature reconstructs a complete conversation between two hosts, so the option offered depends on which transport protocol (UDP or TCP) is carrying the application data.

## Question 5 ： Using Wireshark to capture the FTP password.
1. Since the FTP server runs on the same Kali VM as the client, all login traffic stays inside the machine — so I captured on the loopback interface (`lo`).
2. In a terminal I logged in with `ftp 127.0.0.1`, supplying the username `csc5991-student` and password `WSU-csc5991.` at the prompts.
3. FTP sends the username and password unencrypted over the control connection on TCP port 21. Entering `ftp` in the display-filter box isolates the exchange:

![FTP login session in the packet list](ftp-capture-list.png)

4. The packet whose Info column says `Request: PASS WSU-csc5991.` carries the password; opening its FTP protocol fields shows it again as plaintext:

![PASS packet exposing the plaintext password](ftp-pass-packet.png)

5. Right-clicking the packet and picking `Follow → TCP Stream` reassembles the full login dialog, revealing `USER csc5991-student`, `PASS WSU-csc5991`, and `230 Login successful`.