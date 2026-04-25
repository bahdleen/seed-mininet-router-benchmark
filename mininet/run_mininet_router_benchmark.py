#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
from mininet.net import Mininet
from mininet.node import Node, OVSBridge
from mininet.link import TCLink
from mininet.log import setLogLevel
import os
import re
import csv
import time


class LinuxRouter(Node):
    def config(self, **params):
        super().config(**params)
        self.cmd("sysctl -w net.ipv4.ip_forward=1")

    def terminate(self):
        self.cmd("sysctl -w net.ipv4.ip_forward=0")
        super().terminate()


def add_link(net, n1, n2, intf1, ip1, intf2, ip2):
    net.addLink(n1, n2, intfName1=intf1, intfName2=intf2)
    n1.cmd(f"ip addr add {ip1} dev {intf1}")
    n1.cmd(f"ip link set {intf1} up")
    n2.cmd(f"ip addr add {ip2} dev {intf2}")
    n2.cmd(f"ip link set {intf2} up")


def build_net():
    net = Mininet(controller=None, switch=OVSBridge, build=False, link=TCLink)

    r1 = net.addHost("r1", cls=LinuxRouter)
    r2 = net.addHost("r2", cls=LinuxRouter)
    r3 = net.addHost("r3", cls=LinuxRouter)
    r4 = net.addHost("r4", cls=LinuxRouter)
    r5 = net.addHost("r5", cls=LinuxRouter)
    r6 = net.addHost("r6", cls=LinuxRouter)

    net.build()

    add_link(net, r1, r2, "r1-r2", "10.0.12.254/24", "r2-r1", "10.0.12.253/24")
    add_link(net, r2, r3, "r2-r3", "10.0.23.254/24", "r3-r2", "10.0.23.253/24")
    add_link(net, r3, r4, "r3-r4", "10.0.34.254/24", "r4-r3", "10.0.34.253/24")
    add_link(net, r4, r5, "r4-r5", "10.0.45.254/24", "r5-r4", "10.0.45.253/24")
    add_link(net, r5, r6, "r5-r6", "10.0.56.254/24", "r6-r5", "10.0.56.253/24")
    add_link(net, r6, r1, "r6-r1", "10.0.61.253/24", "r1-r6", "10.0.61.254/24")

    for r in [r1, r2, r3, r4, r5, r6]:
        r.cmd("ip link set lo up")

    r1.cmd("ip route replace 10.0.23.0/24 via 10.0.12.253")
    r1.cmd("ip route replace 10.0.34.0/24 via 10.0.12.253")
    r1.cmd("ip route replace 10.0.45.0/24 via 10.0.61.253")
    r1.cmd("ip route replace 10.0.56.0/24 via 10.0.61.253")

    r2.cmd("ip route replace 10.0.34.0/24 via 10.0.23.253")
    r2.cmd("ip route replace 10.0.45.0/24 via 10.0.23.253")
    r2.cmd("ip route replace 10.0.56.0/24 via 10.0.12.254")
    r2.cmd("ip route replace 10.0.61.0/24 via 10.0.12.254")

    r3.cmd("ip route replace 10.0.12.0/24 via 10.0.23.254")
    r3.cmd("ip route replace 10.0.45.0/24 via 10.0.34.253")
    r3.cmd("ip route replace 10.0.56.0/24 via 10.0.34.253")
    r3.cmd("ip route replace 10.0.61.0/24 via 10.0.34.253")

    r4.cmd("ip route replace 10.0.12.0/24 via 10.0.34.254")
    r4.cmd("ip route replace 10.0.23.0/24 via 10.0.34.254")
    r4.cmd("ip route replace 10.0.56.0/24 via 10.0.45.253")
    r4.cmd("ip route replace 10.0.61.0/24 via 10.0.45.253")

    r5.cmd("ip route replace 10.0.12.0/24 via 10.0.56.253")
    r5.cmd("ip route replace 10.0.23.0/24 via 10.0.45.254")
    r5.cmd("ip route replace 10.0.34.0/24 via 10.0.45.254")
    r5.cmd("ip route replace 10.0.61.0/24 via 10.0.56.253")

    r6.cmd("ip route replace 10.0.12.0/24 via 10.0.61.254")
    r6.cmd("ip route replace 10.0.23.0/24 via 10.0.61.254")
    r6.cmd("ip route replace 10.0.34.0/24 via 10.0.56.254")
    r6.cmd("ip route replace 10.0.45.0/24 via 10.0.56.254")

    return net


def parse_ping(out: str):
    loss = ""
    avg = ""
    m = re.search(r'(\d+(?:\.\d+)?)% packet loss', out)
    if m:
        loss = m.group(1)
    m = re.search(r'(?:rtt|round-trip) min/avg/max/(?:mdev|stddev) = [^/]+/([^/]+)/', out)
    if m:
        avg = m.group(1)
    return avg, loss


def parse_iperf_tcp(out: str):
    for line in reversed(out.splitlines()):
        if "receiver" in line and "bits/sec" in line:
            parts = line.split()
            try:
                rate = float(parts[-3])
                unit = parts[-2]
                if unit == "Gbits/sec":
                    return rate * 1000
                if unit == "Mbits/sec":
                    return rate
                if unit == "Kbits/sec":
                    return rate / 1000
            except Exception:
                pass
    return ""


def parse_iperf_udp(out: str):
    rate = ""
    jitter = ""
    loss = ""
    for line in reversed(out.splitlines()):
        if "receiver" in line and "bits/sec" in line:
            parts = line.split()
            try:
                for i, tok in enumerate(parts):
                    if tok in ("Gbits/sec", "Mbits/sec", "Kbits/sec"):
                        raw = float(parts[i-1])
                        if tok == "Gbits/sec":
                            rate = raw * 1000
                        elif tok == "Mbits/sec":
                            rate = raw
                        else:
                            rate = raw / 1000
                    if tok == "ms":
                        jitter = parts[i-1]
                m = re.search(r'\(([\d.]+)%\)', line)
                if m:
                    loss = m.group(1)
            except Exception:
                pass
            break
    return rate, jitter, loss


def main():
    ping_iters = int(os.getenv("PING_ITERS", "100"))
    tcp_iters = int(os.getenv("TCP_ITERS", "100"))
    udp_iters = int(os.getenv("UDP_ITERS", "100"))
    ping_count = int(os.getenv("PING_COUNT", "4"))
    tcp_time = int(os.getenv("TCP_TIME", "10"))
    udp_time = int(os.getenv("UDP_TIME", "10"))
    udp_bw = os.getenv("UDP_BW", "50M")

    root = Path.home() / "network-project" / "results" / "mininet_router"
    raw_dir = root / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = raw_dir / f"mininet_router_results_{ts}.csv"

    pairs = [
        ("r1-r2", "r1", "r2", "10.0.12.253"),
        ("r1-r3", "r1", "r3", "10.0.23.253"),
        ("r3-r2", "r3", "r2", "10.0.12.253"),
        ("r3-r6", "r3", "r6", "10.0.56.253"),
        ("r1-r6", "r1", "r6", "10.0.56.253"),
        ("r2-r5", "r2", "r5", "10.0.45.253"),
        ("r4-r5", "r4", "r5", "10.0.45.253"),
        ("r4-r6", "r4", "r6", "10.0.56.253"),
        ("r6-r1", "r6", "r1", "10.0.12.254"),
    ]

    net = build_net()
    nodes = {n.name: n for n in net.hosts}

    with csv_path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "pair","src_router","dst_router","dst_ip","iteration","test_type",
            "latency_avg_ms","packet_loss_pct","tcp_mbps","udp_mbps","jitter_ms","udp_loss_pct"
        ])

        for pair, src_name, dst_name, dst_ip in pairs:
            src = nodes[src_name]
            dst = nodes[dst_name]

            for i in range(1, ping_iters + 1):
                out = src.cmd(f"ping -c {ping_count} {dst_ip}")
                avg, loss = parse_ping(out)
                writer.writerow([pair, src_name, dst_name, dst_ip, i, "ping", avg, loss, "", "", "", ""])
                print(f"[PING] {pair} {i}/{ping_iters}", flush=True)

            for i in range(1, tcp_iters + 1):
                dst.cmd("pkill -f 'iperf3 -s' >/dev/null 2>&1 || true")
                dst.cmd("iperf3 -s -D")
                time.sleep(1)
                out = src.cmd(f"iperf3 -c {dst_ip} -t {tcp_time}")
                tcp_mbps = parse_iperf_tcp(out)
                writer.writerow([pair, src_name, dst_name, dst_ip, i, "tcp", "", "", tcp_mbps, "", "", ""])
                print(f"[TCP] {pair} {i}/{tcp_iters}", flush=True)

            for i in range(1, udp_iters + 1):
                dst.cmd("pkill -f 'iperf3 -s' >/dev/null 2>&1 || true")
                dst.cmd("iperf3 -s -D")
                time.sleep(1)
                out = src.cmd(f"iperf3 -c {dst_ip} -u -b {udp_bw} -t {udp_time}")
                udp_mbps, jitter, udp_loss = parse_iperf_udp(out)
                writer.writerow([pair, src_name, dst_name, dst_ip, i, "udp", "", "", "", udp_mbps, jitter, udp_loss])
                print(f"[UDP] {pair} {i}/{udp_iters}", flush=True)

    net.stop()
    print(f"Done.\nResults: {csv_path}")


if __name__ == "__main__":
    setLogLevel("warning")
    main()
