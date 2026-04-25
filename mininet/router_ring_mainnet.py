#!/usr/bin/env python3

from pathlib import Path
from mininet.net import Mininet
from mininet.node import Node, OVSBridge
from mininet.cli import CLI
from mininet.log import setLogLevel
from mininet.link import TCLink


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


def run():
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

    # Static routes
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

    # Write live router PIDs for benchmark script
    pid_dir = Path("/home/evil-guest/network-project/mininet")
    pid_dir.mkdir(parents=True, exist_ok=True)
    pid_file = pid_dir / "router_pids.env"

    with pid_file.open("w") as f:
        for r in [r1, r2, r3, r4, r5, r6]:
            f.write(f"{r.name.upper()}_PID={r.pid}\n")

    print(f"Mininet router ring ready. PID file: {pid_file}")
    CLI(net)
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    run()
