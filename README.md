# ICE-4102: Data Communication and Networking Sessional

Two parts: my own Cisco Packet Tracer files, and Python simulations written from the course syllabus.

## Cisco Packet Tracer (my own files, unchanged)

`cisco-packet-tracer/` holds `Lab 1.pkt` to `Lab 7.pkt` and two practice files, `code-practice-num1.pkt` and `code-practice-num2.pkt`. Open them in Cisco Packet Tracer 8 or later. I could not open or describe their contents here, so no results are claimed for them.

## Python simulations (written from the syllabus topics)

These are not my original lab questions, which I no longer have.

`python/networking_lab.py` covers:

- IPv4 subnetting, VLSM and supernetting; IPv6 address expansion
- Internet checksum and 2D parity
- Stop-and-wait, go-back-N and selective repeat throughput under frame loss, with the go-back-N result checked against its formula
- Pure and slotted ALOHA throughput against theory
- Link-state (Dijkstra) and distance-vector (Bellman-Ford) routing
- Real TCP and UDP client/server exchanges over localhost

Outputs: `results/networking_output.txt` and `results/networking_lab.png`.

## Run

```bash
pip install numpy matplotlib
python python/networking_lab.py
```

## Notes and limitations

- The ARQ simulations use a simple round-based model, one window per round trip, with no timers or propagation delay detail.
- Sockets only talk to localhost, so they show the API and the TCP and UDP difference, not real network behaviour.
