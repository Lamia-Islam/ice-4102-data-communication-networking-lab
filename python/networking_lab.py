"""Data communication and networking lab: addressing, error detection, ARQ protocols, MAC protocols, routing, and real TCP/UDP sockets."""
import ipaddress, os, socket, threading, heapq, random, math
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = os.path.join(os.path.dirname(__file__), "..", "results"); lines = []
def say(s=""): print(s); lines.append(s)

say("== IPv4 subnetting ==")
net = ipaddress.ip_network("192.168.10.0/24")
for s in net.subnets(new_prefix=26): say("  %s  mask %s  hosts %d  usable %s - %s  broadcast %s" % (s, s.netmask, s.num_addresses - 2, s[1], s[-2], s.broadcast_address))
say("VLSM for 100, 50, 20 and 10 hosts inside 10.0.0.0/24:")
pool = ipaddress.ip_network("10.0.0.0/24"); cur = int(pool.network_address)
for need in (100, 50, 20, 10):
    bits = math.ceil(math.log2(need + 2)); sub = ipaddress.ip_network((cur, 32 - bits)); say("  %3d hosts -> %s (%d usable)" % (need, sub, sub.num_addresses - 2)); cur += sub.num_addresses
a, b = ipaddress.ip_address("192.168.10.77"), ipaddress.ip_network("192.168.10.64/26"); say("192.168.10.77 in 192.168.10.64/26: %s; supernet of 192.168.0.0/24 and 192.168.1.0/24: %s" % (a in b, list(ipaddress.collapse_addresses([ipaddress.ip_network("192.168.0.0/24"), ipaddress.ip_network("192.168.1.0/24")]))[0]))
v6 = ipaddress.ip_address("2001:db8::1428:57ab"); say("IPv6 %s expands to %s" % (v6.compressed, v6.exploded))

say("\n== Error detection ==")
def inet_checksum(data):
    if len(data) % 2: data += b"\0"
    s = sum((data[i] << 8) + data[i + 1] for i in range(0, len(data), 2))
    while s >> 16: s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF
msg = b"Hello, network!"; c = inet_checksum(msg); msg_even = msg + b"\0"; c = inet_checksum(msg_even); say("Internet checksum of %r (padded to even length) = 0x%04x; verifying message plus checksum gives %d (0 means no error), after flipping one bit it gives %d" % (msg, c, inet_checksum(msg_even + c.to_bytes(2, "big")), inet_checksum(bytes([msg_even[0] ^ 1]) + msg_even[1:] + c.to_bytes(2, "big"))))
def parity2d(rows):
    rp = [sum(r) % 2 for r in rows]; cp = [sum(col) % 2 for col in zip(*rows)]; return rp, cp
data = [[1, 0, 1, 1], [0, 1, 1, 0], [1, 1, 0, 0]]; rp, cp = parity2d(data); data[1][2] ^= 1; rp2, cp2 = parity2d(data)
say("2D parity: a single flipped bit at row %d, column %d is located by the failing parities" % ([i for i in range(3) if rp[i] != rp2[i]][0], [j for j in range(4) if cp[j] != cp2[j]][0]))

say("\n== ARQ protocols (simulation, loss probability 0.2) ==")
def stop_and_wait(n, p, rng):
    t = 0
    for _ in range(n):
        while True:
            t += 1
            if rng.random() > p: break
    return t
def go_back_n(n, p, W, rng):
    """Round-based model: each round trip the sender transmits W frames from the base; frames before the first loss are acknowledged."""
    base = t = 0
    while base < n:
        t += 1; k = 0
        while k < min(W, n - base) and rng.random() > p: k += 1
        base += k
    return t
def selective_repeat(n, p, W, rng):
    """Round-based model: each round trip the sender transmits every unacknowledged frame inside the window; each is lost independently."""
    done = [False] * n; base = t = 0
    while base < n:
        t += 1
        for i in range(base, min(base + W, n)):
            if not done[i] and rng.random() > p: done[i] = True
        while base < n and done[base]: base += 1
    return t
rng = random.Random(5); N = 100000; res = {}
for p in (0.0, 0.1, 0.2, 0.3, 0.4):
    res[p] = (N / stop_and_wait(N, p, rng), N / go_back_n(N, p, 4, rng), N / selective_repeat(N, p, 4, rng))
say("Throughput in frames per round-trip, window 4 (stop-and-wait always has window 1):")
for p, (a_, b_, c_) in res.items(): say("  p=%.1f  stop-and-wait %.3f   go-back-N %.3f   selective repeat %.3f   (go-back-N theory %.3f)" % (p, a_, b_, c_, 4.0 if p == 0 else (1 - p) * (1 - (1 - p) ** 4) / p))

say("\n== MAC protocols: ALOHA ==")
G = np.linspace(0.01, 4, 200); pure = G * np.exp(-2 * G); slot = G * np.exp(-G)
def sim_aloha(G, slots=40000, slotted=True, rng=np.random.default_rng(0)):
    n = rng.poisson(G, slots); return np.mean(n == 1) if slotted else None
say("Theory: pure ALOHA peaks at %.3f (G = 0.5), slotted ALOHA at %.3f (G = 1)" % (pure.max(), slot.max())); say("Simulation of slotted ALOHA at G = 1: throughput %.3f" % sim_aloha(1.0))

say("\n== Routing ==")
graph = {"A": {"B": 7, "C": 9, "F": 14}, "B": {"A": 7, "C": 10, "D": 15}, "C": {"A": 9, "B": 10, "D": 11, "F": 2}, "D": {"B": 15, "C": 11, "E": 6}, "E": {"D": 6, "F": 9}, "F": {"A": 14, "C": 2, "E": 9}}
def dijkstra(src):
    d = {n: math.inf for n in graph}; prev = {}; d[src] = 0; pq = [(0, src)]
    while pq:
        du, u = heapq.heappop(pq)
        if du > d[u]: continue
        for v, w in graph[u].items():
            if du + w < d[v]: d[v] = du + w; prev[v] = u; heapq.heappush(pq, (d[v], v))
    return d, prev
def bellman_ford(src):
    d = {n: math.inf for n in graph}; d[src] = 0
    for _ in range(len(graph) - 1):
        for u in graph:
            for v, w in graph[u].items(): d[v] = min(d[v], d[u] + w)
    return d
d, prev = dijkstra("A"); path = ["E"]
while path[-1] != "A": path.append(prev[path[-1]])
say("Link state (Dijkstra) from A: %s; shortest path A to E: %s" % (d, "->".join(path[::-1]))); say("Distance vector (Bellman-Ford) agrees: %s" % (bellman_ford("A") == d))

say("\n== Real sockets on localhost ==")
def tcp_server(ready, port):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); s.listen(); ready.set()
    c, _ = s.accept(); c.sendall(c.recv(1024).upper()); c.close(); s.close()
ev = threading.Event(); th = threading.Thread(target=tcp_server, args=(ev, 50123)); th.start(); ev.wait()
cl = socket.socket(); cl.connect(("127.0.0.1", 50123)); cl.sendall(b"hello over tcp"); reply = cl.recv(1024); cl.close(); th.join(); say("TCP client sent 'hello over tcp', server replied %r" % reply)
us = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); us.bind(("127.0.0.1", 50124)); uc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); uc.sendto(b"hello over udp", ("127.0.0.1", 50124)); data, addr = us.recvfrom(1024); say("UDP datagram received: %r from port %d (no connection set-up)" % (data, addr[1])); us.close(); uc.close()

fig, ax = plt.subplots(1, 3, figsize=(15, 4)); ps = list(res)
for i, nm in enumerate(["stop-and-wait", "go-back-N", "selective repeat"]): ax[0].plot(ps, [res[p][i] for p in ps], "o-", label=nm)
ax[0].set_xlabel("frame loss probability"); ax[0].set_ylabel("frames per round-trip"); ax[0].set_title("ARQ throughput"); ax[0].legend(); ax[0].grid(alpha=.4)
ax[1].plot(G, pure, "k", label="pure ALOHA"); ax[1].plot(G, slot, "C7", label="slotted ALOHA"); ax[1].set_xlabel("offered load G"); ax[1].set_ylabel("throughput S"); ax[1].set_title("ALOHA"); ax[1].legend(); ax[1].grid(alpha=.4)
import itertools
pos = {"A": (0, 1), "B": (1, 2), "C": (1, 0.5), "D": (2.5, 2), "E": (3, 0.5), "F": (2, 0)}
for u, v in itertools.combinations(graph, 2):
    if v in graph[u]: ax[2].plot(*zip(pos[u], pos[v]), "C7"); ax[2].text(*np.mean([pos[u], pos[v]], 0), graph[u][v], fontsize=8)
for n, (x, y) in pos.items(): ax[2].plot(x, y, "ko", ms=14); ax[2].text(x, y, n, color="w", ha="center", va="center")
ax[2].axis("off"); ax[2].set_title("Routing example graph")
plt.tight_layout(); plt.savefig(os.path.join(OUT, "networking_lab.png"), dpi=130)
open(os.path.join(OUT, "networking_output.txt"), "w").write("\n".join(lines) + "\n")
