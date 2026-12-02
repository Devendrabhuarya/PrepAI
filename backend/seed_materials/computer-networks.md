# Computer Networks: Interview Study Notes

## Flow control vs congestion control
Flow control protects the receiver from being overwhelmed. In TCP, the receiver advertises a receive window (rwnd) reflecting available receive-buffer capacity. Congestion control protects the network from overload; TCP adjusts its congestion window (cwnd) based on congestion signals and its congestion-control algorithm. A sender’s effective limit is generally constrained by both windows, commonly described as min(rwnd, cwnd).

## TCP vs UDP
TCP is a connection-oriented transport protocol that provides an ordered byte stream and retransmission-based reliability. UDP sends datagrams without built-in delivery, ordering, or retransmission guarantees. Applications may choose UDP when low overhead and application-controlled recovery are useful, such as some real-time media and DNS exchanges.

## TCP handshake and teardown
The three-way handshake exchanges SYN, SYN-ACK, and ACK to establish initial sequence-number state and confirm both directions can communicate. Connection termination is directional; FIN and ACK exchange behavior means a graceful close is commonly described as a four-segment process, though segments may be combined.

## HTTP and DNS
HTTP is an application-layer protocol used for web communication. HTTPS protects HTTP with TLS. DNS translates names to records such as IP addresses, using caching and a hierarchy of resolvers and authoritative servers. DNS results can be cached according to TTL values.

## Latency and throughput
Latency is the time required for an operation or message to travel through a system; throughput is the amount of work completed per unit time. High throughput does not necessarily imply low latency. Queueing, retransmissions, processing time, and bandwidth can affect them differently.
